import os
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.base import Machine, Complaint, Department, Engineer, Customer, ServiceCoverage
from app.schemas.base import (
    ChatbotMachineVerify, ComplaintCreate, MachineBase, ComplaintAnalyze, 
    MachineVerifyResponse, CustomerBase, ImageAnalysisResponse
)
from datetime import date
from app.utils.chatbot_logic import classify_complaint, is_meaningful_complaint, analyze_complaint
from app.utils.ai_assignment import assign_engineer_ai
from app.utils.engineer_utils import sync_engineer_availability
from app.services.image_analysis import analyze_machine_image

router = APIRouter()

CUSTOMER_POOL = [
    "Arun Kumar",
    "Karthik Raj",
    "Vignesh Kumar",
    "Surya Prakash",
    "Naveen Raj",
    "Santhosh Kumar",
    "Harish R",
    "Dinesh Kumar",
    "Pradeep S",
    "Rohit Kumar",
    "Ajay Raj",
    "Suresh B",
    "Rahul Kumar",
    "Manoj R",
    "Vijay Anand",
    "Ashwin Kumar",
    "Gokul Raj",
    "Bharath S",
    "Akash Kumar",
    "Jeevan R",
    "Nithin Kumar",
    "Mohan Raj",
    "Ramesh B",
    "Deepak Kumar",
    "Lokesh S",
    "Pranav Raj",
    "Sanjay Kumar",
    "Kavin R",
    "Dhanush S",
    "Arun Prakash",
    "Karthick M",
    "Vishal Kumar",
    "Bala Murugan",
    "Ganesh R",
    "Naveen S",
    "Ranjith Kumar",
    "Siddharth R",
    "Tarun Kumar",
    "Varun Raj",
    "Akhil S",
    "Yashwanth Kumar",
    "Siva Prakash",
    "Surendran R",
    "Mani Kumar",
    "Ashok B",
    "Madhan S",
    "Abhishek Kumar",
    "Rohit Raj",
    "Senthil Kumar",
    "Prakash R"
]

ADDRESS_POOL = [
    {
        "address": "No. 14, MGR Salai, SIDCO Industrial Estate, Guindy, Chennai, Tamil Nadu - 600032, India",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "pincode": "600032"
    },
    {
        "address": "Plot No. 85, 3rd Cross Street, Ambattur Industrial Estate, Chennai, Tamil Nadu - 600058, India",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "pincode": "600058"
    },
    {
        "address": "Door No. 10/237, Pollachi Main Road, Eachanari, Coimbatore, Tamil Nadu - 641021, India",
        "city": "Coimbatore",
        "state": "Tamil Nadu",
        "pincode": "641021"
    },
    {
        "address": "No. 45, Phase-II, SIPCOT Industrial Complex, Hosur, Tamil Nadu - 635126, India",
        "city": "Hosur",
        "state": "Tamil Nadu",
        "pincode": "635126"
    },
    {
        "address": "Plot No. 112, Central Avenue, Sriperumbudur Industrial Zone, Kanchipuram, Tamil Nadu - 602105, India",
        "city": "Kanchipuram",
        "state": "Tamil Nadu",
        "pincode": "602105"
    },
    {
        "address": "Door No. 28, Heavy Industrial Area, Ranipet, Vellore, Tamil Nadu - 632401, India",
        "city": "Ranipet",
        "state": "Tamil Nadu",
        "pincode": "632401"
    },
    {
        "address": "No. 7, Trichy Main Road, Thuvakudi Industrial Estate, Tiruchirappalli, Tamil Nadu - 620015, India",
        "city": "Tiruchirappalli",
        "state": "Tamil Nadu",
        "pincode": "620015"
    },
    {
        "address": "Plot No. 54, Madurai-Melur Road, K.Pudur Industrial Estate, Madurai, Tamil Nadu - 625007, India",
        "city": "Madurai",
        "state": "Tamil Nadu",
        "pincode": "625007"
    },
    {
        "address": "No. 18, SIPCOT Complex, Perundurai, Erode, Tamil Nadu - 638052, India",
        "city": "Erode",
        "state": "Tamil Nadu",
        "pincode": "638052"
    },
    {
        "address": "Door No. 99, Karur Main Road, SIDCO Industrial Park, Salem, Tamil Nadu - 636005, India",
        "city": "Salem",
        "state": "Tamil Nadu",
        "pincode": "636005"
    }
]

def get_detailed_address(db: Session) -> dict:
    count = db.query(Customer).count()
    return ADDRESS_POOL[count % len(ADDRESS_POOL)]

def ensure_detailed_address(customer: Customer, db: Session):
    if not customer:
        return
    if not customer.address or customer.address.strip() in ["Chennai, Tamil Nadu", "Chennai", "Tamil Nadu", "India"]:
        addr_data = get_detailed_address(db)
        customer.address = addr_data["address"]
        customer.city = addr_data["city"]
        customer.state = addr_data["state"]
        db.commit()
        db.refresh(customer)

def get_next_available_customer_name(db: Session) -> str:
    assigned_names = {c[0].strip() for c in db.query(Customer.name).all() if c[0] and c[0].strip()}
    for candidate_name in CUSTOMER_POOL:
        if candidate_name.strip() not in assigned_names:
            return candidate_name
    count = db.query(Customer).count() + 1
    return f"Customer {count}"

def get_machine(db: Session, serial_number: str) -> Optional[Machine]:
    if not serial_number or not serial_number.strip():
        return None
    clean_serial = serial_number.strip().upper()
    machine = db.query(Machine).filter(
        func.upper(func.trim(Machine.serial_number)) == clean_serial
    ).first()
    return machine

@router.post("/verify-machine", response_model=MachineVerifyResponse)
def verify_machine(request: ChatbotMachineVerify, db: Session = Depends(get_db)):
    if not request.serial_number or not request.serial_number.strip():
        raise HTTPException(
            status_code=400, 
            detail="Please enter a valid machine serial number."
        )
    machine = get_machine(db, request.serial_number)
    if not machine:
        raise HTTPException(
            status_code=404, 
            detail="❌ Machine not found. Please check the machine serial number and try again."
        )
        
    customer_info = None
    if machine.customer:
        if not machine.customer.company_name:
            machine.customer.company_name = "Barani Hydraulics India Private Limited"
        customer_info = CustomerBase.model_validate(machine.customer)

    past_complaints = db.query(Complaint).filter(
        Complaint.machine_id == machine.id
    ).order_by(Complaint.created_at.desc()).all()

    repair_history = []
    for cmp in past_complaints:
        dept_name = cmp.department.name if cmp.department else "Unassigned"
        eng_name = cmp.engineer.name if cmp.engineer else "Unassigned"
        repair_history.append({
            "complaint_number": cmp.complaint_number,
            "date": cmp.created_at.strftime("%Y-%m-%d") if cmp.created_at else "N/A",
            "issue": cmp.complaint_type or cmp.description or "General Service",
            "department": dept_name,
            "engineer": eng_name,
            "work_done": cmp.work_done or "N/A",
            "status": cmp.status
        })

    is_in_warranty = False
    if machine.warranty_end_date and machine.warranty_end_date >= date.today():
        is_in_warranty = True

    return {
        "id": machine.id,
        "serial_number": machine.serial_number,
        "model": machine.model or f"BH Machine ({machine.serial_number})",
        "machine_type": machine.machine_type or "Hydraulic System",
        "installation_date": str(machine.installation_date) if machine.installation_date else None,
        "warranty_status": "Active Warranty" if is_in_warranty else "Standard Support",
        "customer": customer_info,
        "repair_history": repair_history
    }

@router.get("/check-duplicate")
def check_duplicate(serial_number: str, db: Session = Depends(get_db)):
    machine = get_machine(db, serial_number)
    if not machine:
        return {"has_duplicate": False}
        
    active_complaints = db.query(Complaint).filter(
        Complaint.machine_id == machine.id,
        Complaint.status.notin_(["Completed", "Closed"])
    ).order_by(Complaint.created_at.desc()).first()
    
    if active_complaints:
        return {
            "has_duplicate": True, 
            "existing_complaint_number": active_complaints.complaint_number,
            "status": active_complaints.status,
            "issue": active_complaints.complaint_type,
            "engineer_name": active_complaints.engineer.name if active_complaints.engineer else None,
            "scheduled_visit_date": str(active_complaints.scheduled_visit_date) if active_complaints.scheduled_visit_date else None,
            "scheduled_visit_time": str(active_complaints.scheduled_visit_time) if active_complaints.scheduled_visit_time else None
        }
    return {"has_duplicate": False}

@router.post("/analyze-and-assign")
def analyze_and_assign(request: ComplaintAnalyze, db: Session = Depends(get_db)):
    # 1. Validate description for Other Problem / custom description
    if request.description and not is_meaningful_complaint(request.description):
        return {
            "success": False,
            "error_type": "meaningless_input",
            "message": "Please describe your issue clearly so that we can understand and assist you better."
        }

    # 2. Analyze complaint to identify department
    classification = analyze_complaint(request.complaint_type or "General", request.description, db)
    dept_id = classification.get("primary_department_id")
    dept = db.query(Department).filter(Department.id == dept_id).first() if dept_id else None
    
    if not dept:
        return {
            "success": True,
            "department_id": None,
            "department_name": "Admin Review / Unclassified",
            "engineer_id": None,
            "engineer_name": None,
            "status": "Engineer Assignment Pending",
            "reason": "Department could not be automatically identified. Sent for Admin Review.",
            "matching_skills": None,
            "confidence_score": "Low"
        }

    # 3. AI Automatically Select Suitable Engineer (strictly within identified department)
    ai_res = assign_engineer_ai(
        db=db,
        department_id=dept.id,
        complaint_type=request.complaint_type or "General",
        description=request.description or ""
    )

    return {
        "success": True,
        "department_id": dept.id,
        "department_name": dept.name,
        "engineer_id": ai_res["engineer_id"],
        "engineer_name": ai_res["engineer_name"],
        "status": ai_res["status"],
        "reason": ai_res["reason"],
        "matching_skills": ai_res["matching_skills"],
        "confidence_score": ai_res["confidence_score"]
    }

@router.post("/analyze-issue")
def analyze_issue(request: ComplaintAnalyze, db: Session = Depends(get_db)):
    return analyze_and_assign(request, db)

@router.post("/analyze-image", response_model=ImageAnalysisResponse)
async def analyze_image(
    file: UploadFile = File(...),
    description: Optional[str] = Form(None),
    serial_number: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):

    """
    AI-Based Multimodal Image Complaint Analysis Endpoint.
    Validates, preprocesses, and analyzes uploaded machine/component image.
    Classifies issue into 1 of 7 Barani Hydraulics departments and connects
    to the existing heuristic engineer assignment.
    """
    try:
        file_bytes = await file.read()
        if not file_bytes:
            raise HTTPException(status_code=400, detail="The uploaded image file is empty.")

        # Ensure upload folder exists
        upload_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")
        os.makedirs(upload_dir, exist_ok=True)
        
        orig_ext = os.path.splitext(file.filename or "")[1].lower()
        if not orig_ext:
            orig_ext = ".jpg"
            
        safe_filename = f"cmp_{uuid.uuid4().hex[:12]}{orig_ext}"
        save_path = os.path.join(upload_dir, safe_filename)
        
        with open(save_path, "wb") as f:
            f.write(file_bytes)
            
        image_ref = f"/uploads/{safe_filename}"
        
        # Analyze image with Multimodal AI service
        analysis = await analyze_machine_image(
            file_bytes=file_bytes,
            filename=file.filename or safe_filename,
            content_type=file.content_type,
            customer_description=description,
            image_reference_path=image_ref,
            db=db
        )
        
        # Connect to existing engineer assignment algorithm
        if analysis.department_id:
            eng_res = assign_engineer_ai(
                db=db,
                department_id=analysis.department_id,
                complaint_type=analysis.problem_detected,
                description=analysis.explanation
            )
            analysis.assigned_engineer_id = eng_res.get("engineer_id")
            analysis.assigned_engineer_name = eng_res.get("engineer_name")
            analysis.assignment_reason = eng_res.get("reason")
            analysis.matching_skills = eng_res.get("matching_skills")
            
        return analysis
    except HTTPException:
        raise
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Image analysis failed: {str(e)}")

@router.post("/register-complaint")

def register_complaint(request: ComplaintCreate, db: Session = Depends(get_db)):
    # 1. Verify / Get Machine
    machine = get_machine(db, request.serial_number)
    if not machine:
        raise HTTPException(
            status_code=404, 
            detail="❌ Machine not found. Please check the machine serial number and try again."
        )
        
    # Ensure Customer exists and is linked to Machine & Complaint
    customer = machine.customer
    if not customer:
        if machine.customer_id:
            customer = db.query(Customer).filter(Customer.id == machine.customer_id).first()
        if not customer and request.phone:
            customer = db.query(Customer).filter(Customer.phone == request.phone.strip()).first()
        if not customer:
            cust_name = get_next_available_customer_name(db)
            customer = Customer(
                name=cust_name,
                company_name="Barani Hydraulics India Private Limited",
                phone=request.phone.strip() if request.phone else "9876543210",
                address=request.full_address or request.location or "Chennai, Tamil Nadu",
                city=request.city or request.district or "Chennai",
                state=request.state or "Tamil Nadu",
                status="Active"
            )
            db.add(customer)
            db.commit()
            db.refresh(customer)
        machine.customer_id = customer.id
        db.commit()
        db.refresh(machine)
    else:
        if request.phone:
            customer.phone = request.phone.strip()
        if request.city and not customer.city:
            customer.city = request.city
        if request.state and not customer.state:
            customer.state = request.state
        if request.full_address and not customer.address:
            customer.address = request.full_address
        db.commit()
        
    # 2. Check meaningful input if description present
    if request.description and not is_meaningful_complaint(request.description):
        return {
            "success": False,
            "error_type": "meaningless_input",
            "message": "Please describe your issue clearly so that we can understand and assist you better."
        }
    
    # 3. Use passed department & engineer assignment or analyze if missing
    dept_id = request.department_id
    assigned_engineer_id = request.engineer_id
    initial_status = request.status
    reason = request.assignment_reason
    ai_matching_skills = request.matching_skills
    ai_confidence = request.ai_confidence_score

    if not dept_id:
        assignment_result = analyze_and_assign(
            ComplaintAnalyze(complaint_type=request.complaint_type or "General", description=request.description),
            db
        )
        dept_id = assignment_result.get("department_id")
        assigned_engineer_id = assignment_result.get("engineer_id")
        initial_status = assignment_result.get("status", "New")
        reason = assignment_result.get("reason")
        ai_matching_skills = assignment_result.get("matching_skills")
        ai_confidence = assignment_result.get("confidence_score")

    if not initial_status:
        initial_status = "Assigned" if assigned_engineer_id else "Engineer Assignment Pending"

    # 4. Generate Complaint ID (CMP-YYYY-XXXX format)
    from datetime import datetime
    import re
    year = datetime.now().year
    prefix = f"CMP-{year}-"
    
    year_complaints = db.query(Complaint.complaint_number).filter(
        Complaint.complaint_number.like(f"{prefix}%")
    ).all()
    
    max_num = 0
    for (cmp_num,) in year_complaints:
        match = re.search(r'CMP-\d{4}-(\d+)', cmp_num)
        if match:
            num = int(match.group(1))
            if num > max_num:
                max_num = num
                
    new_id_num = max_num + 1
    complaint_number = f"{prefix}{new_id_num:04d}"
    
    while db.query(Complaint).filter(Complaint.complaint_number == complaint_number).first():
        new_id_num += 1
        complaint_number = f"{prefix}{new_id_num:04d}"

    # 5. Clean Complaint Issue Name (Replace "Other Problem" with actual user text)
    final_complaint_type = request.complaint_type or "General"
    if final_complaint_type.startswith("Other Problem"):
        if request.description and not request.description.startswith("Other Problem"):
            final_complaint_type = request.description
        else:
            final_complaint_type = "General Hydraulic Issue"

    final_description = request.description
    if final_description and final_description.startswith("Other Problem"):
        final_description = final_complaint_type

    full_loc = request.full_address or request.location
    new_complaint = Complaint(
        complaint_number=complaint_number,
        customer_id=machine.customer_id,
        machine_id=machine.id,
        complaint_type=final_complaint_type,
        description=final_description,
        location=full_loc,
        door_no=request.door_no,
        street=request.street,
        city=request.city,
        district=request.district,
        state=request.state,
        country=request.country or "India",
        area=request.area,
        pincode=request.pincode,
        full_address=request.full_address or full_loc,
        department_id=dept_id,
        assignment_reason=reason,
        matching_skills=ai_matching_skills,
        ai_confidence_score=ai_confidence,
        engineer_id=assigned_engineer_id,
        image_reference=request.image_reference,
        ai_detected_problem=request.ai_detected_problem,
        ai_detected_department=request.ai_detected_department,
        ai_severity=request.ai_severity,
        ai_confidence=request.ai_confidence,
        ai_analysis_summary=request.ai_analysis_summary,
        status=initial_status
    )
    
    db.add(new_complaint)
    db.commit()

    # Dynamic Engineer Availability Update
    if assigned_engineer_id:
        sync_engineer_availability(db, assigned_engineer_id)

    db.refresh(new_complaint)
    
    department = db.query(Department).filter(Department.id == dept_id).first() if dept_id else None
    assigned_engineer = db.query(Engineer).filter(Engineer.id == assigned_engineer_id).first() if assigned_engineer_id else None
    
    return {
        "success": True,
        "complaint_number": new_complaint.complaint_number,
        "machine_serial": machine.serial_number,
        "issue": new_complaint.complaint_type,
        "status": new_complaint.status,
        "department_name": department.name if department else "Unknown",
        "assigned_engineer": assigned_engineer.name if assigned_engineer else None
    }

from pydantic import BaseModel
from typing import Optional

class ComplaintLocationUpdate(BaseModel):
    complaint_number: str
    state: str
    city: str
    area: Optional[str] = None
    pincode: Optional[str] = None
    full_address: Optional[str] = None

@router.post("/update-location")
def update_location(request: ComplaintLocationUpdate, db: Session = Depends(get_db)):
    complaint = db.query(Complaint).filter(Complaint.complaint_number == request.complaint_number).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
        
    complaint.state = request.state
    complaint.city = request.city
    complaint.area = request.area
    complaint.pincode = request.pincode
    complaint.full_address = request.full_address
    complaint.location = request.full_address
    
    db.commit()
    return {"success": True, "message": "Location updated successfully"}

class CustomerUpdateReq(BaseModel):
    serial_number: str
    phone: Optional[str] = None
    address: Optional[str] = None
    area: Optional[str] = None
    pincode: Optional[str] = None

@router.post("/update-customer")
def update_customer_details(request: CustomerUpdateReq, db: Session = Depends(get_db)):
    machine = get_machine(db, request.serial_number)
    if not machine or not machine.customer:
        raise HTTPException(status_code=404, detail="Machine/Customer not found")
    
    cust = machine.customer
    if request.phone:
        cust.phone = request.phone.strip()
    if request.address:
        cust.address = request.address.strip()
    if request.area:
        cust.area = request.area.strip()
    if request.pincode:
        cust.pincode = request.pincode.strip()
    if not cust.company_name:
        cust.company_name = "Barani Hydraulics India Private Limited"
    if not cust.name or cust.name.startswith("Customer (") or cust.name == "Barani Valued Client":
        cust.name = get_next_available_customer_name(db)
    db.commit()
    db.refresh(cust)
    return {
        "success": True, 
        "message": "Customer details updated successfully",
        "customer": CustomerBase.model_validate(cust)
    }

class ChatbotScheduleRequest(BaseModel):
    complaint_number: str
    visit_date: str
    visit_time: str
    reschedule_reason: Optional[str] = None

MONTH_MAP = {
    'jan': 1, 'january': 1,
    'feb': 2, 'february': 2,
    'mar': 3, 'march': 3,
    'apr': 4, 'april': 4,
    'may': 5,
    'jun': 6, 'june': 6,
    'jul': 7, 'july': 7,
    'aug': 8, 'august': 8,
    'sep': 9, 'september': 9, 'sept': 9,
    'oct': 10, 'october': 10,
    'nov': 11, 'november': 11,
    'dec': 12, 'december': 12
}

def parse_date_and_time(date_str: str, time_str: str = ""):
    import re
    from datetime import datetime, date, time, timedelta

    combined_str = f"{date_str or ''} {time_str or ''}".strip()
    if not combined_str:
        raise HTTPException(status_code=400, detail="Visit date and time cannot be empty.")

    now = datetime.now()

    # 1. Extract Time
    parsed_time = None
    t_match = re.search(r'\b(\d{1,2})(?:[:.](\d{2}))?\s*(am|pm|AM|PM)\b', combined_str)
    if not t_match:
        t_match = re.search(r'\b(\d{1,2})[:.](\d{2})(?:[:.](\d{2}))?\b', combined_str)

    if t_match:
        hr = int(t_match.group(1))
        mn = int(t_match.group(2)) if t_match.group(2) else 0
        ampm = t_match.group(3).lower() if len(t_match.groups()) >= 3 and t_match.group(3) else None

        if ampm == 'pm' and hr < 12:
            hr += 12
        elif ampm == 'am' and hr == 12:
            hr = 0

        try:
            parsed_time = time(hr, mn)
        except ValueError:
            parsed_time = time(10, 0)
    else:
        # Check if time_str has isolated time format
        if time_str and time_str.strip():
            clean_t = time_str.strip()
            time_formats = ["%H:%M:%S", "%H:%M", "%I:%M %p", "%I:%M%p", "%I %p", "%I.%M %p", "%I.%M%p"]
            for fmt in time_formats:
                try:
                    parsed_time = datetime.strptime(clean_t, fmt).time()
                    break
                except ValueError:
                    pass
        if not parsed_time:
            parsed_time = time(10, 0)

    # 2. Extract Date
    clean_str = re.sub(r'\b\d{1,2}(?:[:.]\d{2})?\s*(?:am|pm|AM|PM)\b', '', combined_str, flags=re.IGNORECASE).strip()
    clean_str = re.sub(r'Custom Visit Slot:\s*', '', clean_str, flags=re.IGNORECASE).strip()
    clean_str = re.sub(r'(\d+)(st|nd|rd|th)', r'\1', clean_str, flags=re.IGNORECASE)

    parsed_date = None

    # Standard YYYY-MM-DD or YYYY/MM/DD
    iso_match = re.search(r'\b(\d{4})[-/](\d{1,2})[-/](\d{1,2})\b', clean_str)
    if iso_match:
        y, m, d = int(iso_match.group(1)), int(iso_match.group(2)), int(iso_match.group(3))
        try:
            parsed_date = date(y, m, d)
        except ValueError:
            pass

    # Standard DD-MM-YYYY or DD/MM/YYYY or DD-MM-YY
    if not parsed_date:
        dmy_match = re.search(r'\b(\d{1,2})[-/](\d{1,2})[-/](\d{2,4})\b', clean_str)
        if dmy_match:
            d, m, y = int(dmy_match.group(1)), int(dmy_match.group(2)), int(dmy_match.group(3))
            if y < 100:
                y += 2000
            try:
                parsed_date = date(y, m, d)
            except ValueError:
                pass

    # Day + Month Name (e.g., "23 Aug", "23 August 2026", "Aug 23")
    if not parsed_date:
        month_pattern = '|'.join(MONTH_MAP.keys())
        dm_match = re.search(rf'\b(\d{{1,2}})\s+({month_pattern})\b', clean_str, re.IGNORECASE)
        md_match = re.search(rf'\b({month_pattern})\s+(\d{{1,2}})\b', clean_str, re.IGNORECASE)

        y_match = re.search(r'\b(20\d{2})\b', clean_str)
        year_val = int(y_match.group(1)) if y_match else now.year

        if dm_match:
            d_val = int(dm_match.group(1))
            m_val = MONTH_MAP[dm_match.group(2).lower()]
            try:
                parsed_date = date(year_val, m_val, d_val)
            except ValueError:
                pass
        elif md_match:
            d_val = int(md_match.group(2))
            m_val = MONTH_MAP[md_match.group(1).lower()]
            try:
                parsed_date = date(year_val, m_val, d_val)
            except ValueError:
                pass

    # Fallback to datetime.strptime for standard date strings
    if not parsed_date:
        clean_d = (date_str or '').strip()
        date_formats = ["%Y-%m-%d", "%d %b %Y", "%d %B %Y", "%d-%m-%Y", "%d/%m/%Y", "%d %b", "%d %B"]
        for fmt in date_formats:
            try:
                parsed_dt = datetime.strptime(clean_d, fmt)
                if fmt in ["%d %b", "%d %B"]:
                    parsed_date = date(now.year, parsed_dt.month, parsed_dt.day)
                else:
                    parsed_date = parsed_dt.date()
                break
            except ValueError:
                pass

    if not parsed_date:
        raise HTTPException(status_code=400, detail="Invalid visit date format. Please enter date like '23 Aug 10:00 AM' or '2026-08-23'.")

    if parsed_date < now.date():
        raise HTTPException(status_code=400, detail="Cannot schedule a visit in the past. Please select a future date.")

    if parsed_date == now.date():
        combined_dt = datetime.combine(parsed_date, parsed_time)
        if combined_dt < (now - timedelta(minutes=5)):
            raise HTTPException(status_code=400, detail="Cannot schedule a visit in the past time today.")

    return parsed_date, parsed_time


@router.post("/schedule-visit")
def schedule_visit_chatbot(request: ChatbotScheduleRequest, db: Session = Depends(get_db)):
    from app.models.base import ComplaintStatusHistory
    if not request.complaint_number or not request.complaint_number.strip():
        raise HTTPException(status_code=400, detail="Complaint number is required")
        
    complaint = db.query(Complaint).filter(
        func.upper(func.trim(Complaint.complaint_number)) == request.complaint_number.strip().upper()
    ).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")

    v_date, v_time = parse_date_and_time(request.visit_date, request.visit_time)

    # Conflict check for engineer's existing appointments
    if complaint.engineer_id:
        eng = db.query(Engineer).filter(Engineer.id == complaint.engineer_id).first()
        if eng and eng.availability == "Inactive":
            raise HTTPException(
                status_code=400, 
                detail=f"Assigned engineer {eng.name} is currently inactive and cannot be scheduled."
            )

        conflict = db.query(Complaint).filter(
            Complaint.engineer_id == complaint.engineer_id,
            Complaint.id != complaint.id,
            Complaint.scheduled_visit_date == v_date,
            Complaint.scheduled_visit_time == v_time,
            Complaint.status.notin_(["Completed", "Closed"])
        ).first()

        if conflict:
            formatted_time = v_time.strftime("%I:%M %p")
            eng_name = eng.name if eng else "The assigned engineer"
            raise HTTPException(
                status_code=400,
                detail=f"Engineer {eng_name} is already booked for another appointment on {v_date} at {formatted_time}. Please select an alternative time slot."
            )

    old_status = complaint.status
    complaint.scheduled_visit_date = v_date
    complaint.scheduled_visit_time = v_time
    if request.reschedule_reason:
        complaint.reschedule_reason = request.reschedule_reason.strip()
    complaint.status = "Visit Scheduled"

    history = ComplaintStatusHistory(
        complaint_id=complaint.id,
        old_status=old_status,
        new_status="Visit Scheduled"
    )
    db.add(history)
    db.commit()

    return {
        "success": True,
        "complaint_number": complaint.complaint_number,
        "scheduled_visit_date": str(v_date),
        "scheduled_visit_time": str(v_time),
        "status": complaint.status
    }
