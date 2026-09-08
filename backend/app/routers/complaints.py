from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime
from app.database import get_db
from app.models.base import Complaint, ComplaintStatusHistory, Feedback, Customer, Engineer
from app.schemas.base import ComplaintResponse, FeedbackCreate

router = APIRouter()

from sqlalchemy import func
from app.models.base import Machine

@router.get("/track/{query}", response_model=ComplaintResponse)
def track_complaint(query: str, db: Session = Depends(get_db)):
    if not query or not query.strip():
        raise HTTPException(status_code=400, detail="Please enter a valid Complaint ID or Machine Serial Number.")
        
    clean_q = query.strip().upper()
    
    # 1. Search by exact or case-insensitive complaint_number
    complaint = db.query(Complaint).filter(
        func.upper(func.trim(Complaint.complaint_number)) == clean_q
    ).first()

    # 2. Search without dashes (e.g., CMP20260001)
    if not complaint:
        clean_nodash = clean_q.replace("-", "")
        complaint = db.query(Complaint).filter(
            func.replace(func.upper(func.trim(Complaint.complaint_number)), "-", "") == clean_nodash
        ).first()

    # 3. Search by Machine Serial Number
    if not complaint:
        machine = db.query(Machine).filter(
            func.upper(func.trim(Machine.serial_number)) == clean_q
        ).first()
        if machine:
            complaint = db.query(Complaint).filter(
                Complaint.machine_id == machine.id
            ).order_by(Complaint.created_at.desc()).first()

    # 4. Search by Customer Phone Number
    if not complaint and clean_q.isdigit():
        customer = db.query(Customer).filter(Customer.phone.like(f"%{clean_q}%")).first()
        if customer:
            complaint = db.query(Complaint).filter(
                Complaint.customer_id == customer.id
            ).order_by(Complaint.created_at.desc()).first()

    if not complaint:
        raise HTTPException(status_code=404, detail="❌ Complaint not found. Please check the Complaint ID or Machine Serial Number.")
        
    return complaint

@router.post("/{complaint_number}/feedback")
def submit_feedback(complaint_number: str, request: FeedbackCreate, db: Session = Depends(get_db)):
    complaint = db.query(Complaint).filter(Complaint.complaint_number == complaint_number).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    
    if complaint.status != "Completed":
        raise HTTPException(status_code=400, detail="Can only give feedback for completed complaints")

    # Check if feedback already exists
    existing_feedback = db.query(Feedback).filter(Feedback.complaint_id == complaint.id).first()
    if existing_feedback:
        raise HTTPException(status_code=400, detail="Feedback already submitted for this complaint")

    # Create feedback
    new_feedback = Feedback(
        complaint_id=complaint.id,
        customer_id=complaint.customer_id,
        engineer_id=complaint.engineer_id,
        rating=request.rating,
        comment=request.comment
    )
    db.add(new_feedback)

    # Change status to Closed
    old_status = complaint.status
    complaint.status = "Closed"
    complaint.closed_at = datetime.utcnow()
    
    # Add history record
    history = ComplaintStatusHistory(
        complaint_id=complaint.id,
        old_status=old_status,
        new_status="Closed"
    )
    db.add(history)
    
    db.commit()
    
    return {"success": True, "message": "Feedback submitted successfully. Complaint is now Closed."}
