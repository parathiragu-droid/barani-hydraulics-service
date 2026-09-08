from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List
from app.database import get_db
from app.models.base import Complaint, ComplaintStatusHistory, Engineer, User
from app.schemas.base import ComplaintResponse, ScheduleVisit, CompleteWork, RejectComplaint
from app.auth.jwt_handler import get_current_engineer
from app.utils.engineer_utils import sync_engineer_availability
from app.utils.ai_assignment import assign_engineer_ai

router = APIRouter()

def get_engineer_record(db: Session, user: User):
    engineer = db.query(Engineer).filter(Engineer.user_id == user.id).first()
    if not engineer:
        raise HTTPException(status_code=404, detail="Engineer record not found for this user")
    return engineer

def change_status(db: Session, complaint: Complaint, new_status: str, user: User):
    old_status = complaint.status
    complaint.status = new_status
    history = ComplaintStatusHistory(
        complaint_id=complaint.id,
        old_status=old_status,
        new_status=new_status,
        changed_by=user.id
    )
    db.add(history)
    return complaint

@router.get("/my-complaints", response_model=List[ComplaintResponse])
def get_my_complaints(db: Session = Depends(get_db), current_user: User = Depends(get_current_engineer)):
    engineer = get_engineer_record(db, current_user)
    complaints = db.query(Complaint).filter(Complaint.engineer_id == engineer.id).order_by(Complaint.id.desc()).all()
    return complaints

@router.post("/{complaint_id}/accept")
def accept_complaint(complaint_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_engineer)):
    engineer = get_engineer_record(db, current_user)
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id, Complaint.engineer_id == engineer.id).first()
    
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found or not assigned to you")
    if complaint.status not in ["Assigned", "Visit Scheduled"]:
        raise HTTPException(status_code=400, detail="Only 'Assigned' or 'Visit Scheduled' complaints can be accepted")
        
    new_status = "Visit Scheduled" if complaint.scheduled_visit_date else "Accepted"
    complaint = change_status(db, complaint, new_status, current_user)
    complaint.accepted_at = datetime.utcnow()
    db.commit()
    return {"success": True, "status": complaint.status}


@router.post("/{complaint_id}/reject")
def reject_complaint(complaint_id: int, request: RejectComplaint, db: Session = Depends(get_db), current_user: User = Depends(get_current_engineer)):
    engineer = get_engineer_record(db, current_user)
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id, Complaint.engineer_id == engineer.id).first()
    
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found or not assigned to you")
    if complaint.status not in ["Assigned", "Visit Scheduled"]:
        raise HTTPException(status_code=400, detail="Only 'Assigned' or 'Visit Scheduled' complaints can be rejected")
    if not request.reason or not request.reason.strip():
        raise HTTPException(status_code=400, detail="Rejection reason is required")

    # Collect existing rejected engineer IDs
    rejected_ids = []
    if complaint.rejected_engineer_ids:
        rejected_ids = [int(x.strip()) for x in complaint.rejected_engineer_ids.split(",") if x.strip().isdigit()]
    
    if engineer.id not in rejected_ids:
        rejected_ids.append(engineer.id)

    complaint.rejected_engineer_ids = ",".join(str(x) for x in rejected_ids)
    complaint.rejection_reason = request.reason.strip()
    
    old_engineer_id = engineer.id
    
    # Try AI auto re-assignment to another engineer in the same department
    ai_res = assign_engineer_ai(
        db=db,
        department_id=complaint.department_id,
        complaint_type=complaint.complaint_type or "",
        description=complaint.description or "",
        location=complaint.full_address or complaint.location or "",
        exclude_engineer_ids=rejected_ids
    )

    if ai_res.get("engineer_id"):
        new_engineer_id = ai_res["engineer_id"]
        complaint.engineer_id = new_engineer_id
        complaint.status = "Assigned"
        complaint.assignment_reason = f"Reassigned by AI after rejection by {engineer.name} (Reason: {request.reason.strip()}). {ai_res['reason']}"
        complaint.matching_skills = ai_res.get("matching_skills")
        complaint.ai_confidence_score = ai_res.get("confidence_score")
        
        history = ComplaintStatusHistory(
            complaint_id=complaint.id,
            old_status="Assigned",
            new_status="Assigned",
            changed_by=current_user.id
        )
        db.add(history)
        db.commit()
        
        sync_engineer_availability(db, old_engineer_id)
        sync_engineer_availability(db, new_engineer_id)
        
        return {
            "success": True, 
            "reassigned": True, 
            "new_engineer_name": ai_res["engineer_name"], 
            "status": complaint.status,
            "message": f"Complaint rejected. AI automatically reassigned it to {ai_res['engineer_name']} in the department."
        }
    else:
        complaint.engineer_id = None
        complaint.status = "Engineer Assignment Pending"
        complaint.assignment_reason = f"Rejected by {engineer.name} (Reason: {request.reason.strip()}). No other available engineer in department. Sent for Admin Review."
        
        history = ComplaintStatusHistory(
            complaint_id=complaint.id,
            old_status="Assigned",
            new_status="Engineer Assignment Pending",
            changed_by=current_user.id
        )
        db.add(history)
        db.commit()
        
        sync_engineer_availability(db, old_engineer_id)
        
        return {
            "success": True, 
            "reassigned": False, 
            "new_engineer_name": None, 
            "status": complaint.status,
            "message": "Complaint rejected. No other available engineer in department. Sent for Admin Review."
        }

@router.post("/{complaint_id}/schedule")
def schedule_visit(complaint_id: int, request: ScheduleVisit, db: Session = Depends(get_db), current_user: User = Depends(get_current_engineer)):
    engineer = get_engineer_record(db, current_user)
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id, Complaint.engineer_id == engineer.id).first()
    
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    if complaint.status != "Accepted":
        raise HTTPException(status_code=400, detail="Complaint must be 'Accepted' before scheduling a visit")

    from datetime import timedelta
    scheduled_dt = datetime.combine(request.visit_date, request.visit_time)
    if scheduled_dt < (datetime.now() - timedelta(minutes=5)):
        raise HTTPException(
            status_code=400, 
            detail="Cannot schedule a visit in the past. Please select a future date and time."
        )

    conflict = db.query(Complaint).filter(
        Complaint.engineer_id == engineer.id,
        Complaint.id != complaint.id,
        Complaint.scheduled_visit_date == request.visit_date,
        Complaint.scheduled_visit_time == request.visit_time,
        Complaint.status.notin_(["Completed", "Closed"])
    ).first()
    if conflict:
        formatted_time = request.visit_time.strftime("%I:%M %p")
        raise HTTPException(
            status_code=400,
            detail=f"You already have another service visit scheduled on {request.visit_date} at {formatted_time}."
        )

    complaint.scheduled_visit_date = request.visit_date
    complaint.scheduled_visit_time = request.visit_time
    complaint = change_status(db, complaint, "Visit Scheduled", current_user)
    
    db.commit()
    return {"success": True, "status": complaint.status}

@router.post("/{complaint_id}/start")
def start_work(complaint_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_engineer)):
    engineer = get_engineer_record(db, current_user)
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id, Complaint.engineer_id == engineer.id).first()
    
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    if complaint.status != "Visit Scheduled":
        raise HTTPException(status_code=400, detail="Complaint must be 'Visit Scheduled' before starting work")

    complaint.work_started_at = datetime.utcnow()
    complaint = change_status(db, complaint, "In Progress", current_user)
    
    db.commit()
    return {"success": True, "status": complaint.status}

@router.post("/{complaint_id}/complete")
def complete_work(complaint_id: int, request: CompleteWork, db: Session = Depends(get_db), current_user: User = Depends(get_current_engineer)):
    engineer = get_engineer_record(db, current_user)
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id, Complaint.engineer_id == engineer.id).first()
    
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    if complaint.status != "In Progress":
        raise HTTPException(status_code=400, detail="Complaint must be 'In Progress' before completing")

    complaint.work_done = request.work_done
    complaint.completed_at = datetime.utcnow()
    complaint = change_status(db, complaint, "Completed", current_user)
    
    db.commit()
    sync_engineer_availability(db, engineer.id)
    return {"success": True, "status": complaint.status}

@router.post("/{complaint_id}/customer-not-available")
def mark_customer_not_available(complaint_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_engineer)):
    engineer = get_engineer_record(db, current_user)
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id, Complaint.engineer_id == engineer.id).first()
    
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found or not assigned to you")
        
    old_status = complaint.status
    complaint = change_status(db, complaint, "Customer Not Available", current_user)
    db.commit()
    
    return {
        "success": True, 
        "status": complaint.status,
        "message": "Visit marked as Customer Not Available. Service remains open for customer rescheduling."
    }

