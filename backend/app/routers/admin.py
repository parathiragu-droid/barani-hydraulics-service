from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from app.database import get_db
from app.models.base import Complaint, Customer, Machine, Engineer, User, Department, Feedback
from app.schemas.base import ComplaintResponse, DashboardStats, ReassignEngineerRequest, CustomerBase, MachineBase, CustomerCreate, MachineCreate, EngineerCreate
from app.auth.jwt_handler import get_current_admin, get_password_hash
from app.utils.engineer_utils import sync_engineer_availability
from app.routers.chatbot import get_next_available_customer_name

router = APIRouter()

@router.get("/dashboard-stats", response_model=DashboardStats)
def get_dashboard_stats(db: Session = Depends(get_db), current_admin: User = Depends(get_current_admin)):
    total_complaints = db.query(Complaint).count()
    new_complaints = db.query(Complaint).filter(Complaint.status.in_(["New", "Assigned", "Engineer Assignment Pending"])).count()
    accepted_complaints = db.query(Complaint).filter(Complaint.status == "Accepted").count()
    visit_scheduled = db.query(Complaint).filter(Complaint.status == "Visit Scheduled").count()
    in_progress = db.query(Complaint).filter(Complaint.status == "In Progress").count()
    completed = db.query(Complaint).filter(Complaint.status == "Completed").count()
    closed = db.query(Complaint).filter(Complaint.status == "Closed").count()
    
    total_customers = db.query(Customer).count()
    total_machines = db.query(Machine).count()
    available_engineers = db.query(Engineer).filter(Engineer.availability == "Available").count()

    return {
        "total_complaints": total_complaints,
        "new_complaints": new_complaints,
        "accepted_complaints": accepted_complaints,
        "visit_scheduled": visit_scheduled,
        "in_progress": in_progress,
        "completed": completed,
        "closed": closed,
        "total_customers": total_customers,
        "total_machines": total_machines,
        "available_engineers": available_engineers
    }

@router.get("/complaints", response_model=List[ComplaintResponse])
def get_all_complaints(db: Session = Depends(get_db), current_admin: User = Depends(get_current_admin)):
    return db.query(Complaint).all()

@router.get("/engineers")
def get_engineers(db: Session = Depends(get_db), current_admin: User = Depends(get_current_admin)):
    engineers = db.query(Engineer).all()
    return [{"id": e.id, "name": e.name, "department_id": e.department_id, "department": e.department.name if e.department else "Unassigned", "specialization": e.specialization, "availability": e.availability, "phone": e.phone, "email": e.email, "location": e.location, "username": e.user.username if e.user else e.name.lower().replace(" ", "")} for e in engineers]

@router.get("/departments")
def get_departments(db: Session = Depends(get_db), current_admin: User = Depends(get_current_admin)):
    departments = db.query(Department).all()
    return [{
        "id": d.id,
        "name": d.name,
        "capacity": d.capacity,
        "current_engineer_count": db.query(Engineer).filter(Engineer.department_id == d.id).count()
    } for d in departments]

@router.post("/complaints/{complaint_id}/reassign")
def reassign_engineer(complaint_id: int, request: ReassignEngineerRequest, db: Session = Depends(get_db), current_admin: User = Depends(get_current_admin)):
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
        
    engineer = db.query(Engineer).filter(Engineer.id == request.engineer_id).first()
    if not engineer:
        raise HTTPException(status_code=404, detail="Engineer not found")
        
    old_engineer_id = complaint.engineer_id
    complaint.engineer_id = engineer.id
    if complaint.status == "Engineer Assignment Pending" or complaint.status == "New":
        complaint.status = "Assigned"
    complaint.assignment_reason = f"Manually assigned by Admin to {engineer.name}"
    complaint.ai_confidence_score = "Manual Override"
    
    db.commit()
    if old_engineer_id:
        sync_engineer_availability(db, old_engineer_id)
    sync_engineer_availability(db, engineer.id)
    return {"success": True, "message": "Engineer reassigned successfully"}

@router.delete("/complaints/{complaint_id}")
def delete_complaint(complaint_id: int, db: Session = Depends(get_db), current_admin: User = Depends(get_current_admin)):
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
        
    eng_id = complaint.engineer_id
    db.delete(complaint)
    db.commit()
    if eng_id:
        sync_engineer_availability(db, eng_id)
    return {"success": True, "message": "Complaint deleted successfully"}

@router.get("/customers", response_model=List[CustomerBase])
def get_customers(db: Session = Depends(get_db), current_admin: User = Depends(get_current_admin)):
    return db.query(Customer).all()

@router.get("/machines", response_model=List[MachineBase])
def get_machines(db: Session = Depends(get_db), current_admin: User = Depends(get_current_admin)):
    return db.query(Machine).all()

@router.delete("/customers/{customer_id}")
def delete_customer(customer_id: int, db: Session = Depends(get_db), current_admin: User = Depends(get_current_admin)):
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
        
    complaints = db.query(Complaint).filter(Complaint.customer_id == customer_id).all()
    affected_engineers = set(c.engineer_id for c in complaints if c.engineer_id)
    
    for cmp in complaints:
        db.delete(cmp)
        
    machines = db.query(Machine).filter(Machine.customer_id == customer_id).all()
    for m in machines:
        db.delete(m)
        
    db.delete(customer)
    db.commit()
    
    for eng_id in affected_engineers:
        sync_engineer_availability(db, eng_id)
        
    return {"success": True, "message": "Customer deleted successfully"}

@router.delete("/machines/{machine_id}")
def delete_machine(machine_id: int, db: Session = Depends(get_db), current_admin: User = Depends(get_current_admin)):
    machine = db.query(Machine).filter(Machine.id == machine_id).first()
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found")
        
    complaints = db.query(Complaint).filter(Complaint.machine_id == machine_id).all()
    affected_engineers = set(c.engineer_id for c in complaints if c.engineer_id)
    
    for cmp in complaints:
        db.delete(cmp)
        
    db.delete(machine)
    db.commit()
    
    for eng_id in affected_engineers:
        sync_engineer_availability(db, eng_id)
        
    return {"success": True, "message": "Machine deleted successfully"}

@router.post("/customers", response_model=CustomerBase)
def create_customer(customer: CustomerCreate, db: Session = Depends(get_db), current_admin: User = Depends(get_current_admin)):
    name = customer.name.strip() if customer.name and customer.name.strip() else get_next_available_customer_name(db)
    db_customer = Customer(
        name=name,
        phone=customer.phone,
        company_name=customer.company_name or "Barani Hydraulics India Private Limited",
        address=customer.address,
        area=customer.area,
        pincode=customer.pincode,
        city=customer.city or "Chennai",
        state=customer.state or "Tamil Nadu"
    )
    db.add(db_customer)
    db.commit()
    db.refresh(db_customer)
    return db_customer

@router.post("/machines", response_model=MachineBase)
def create_machine(machine: MachineCreate, db: Session = Depends(get_db), current_admin: User = Depends(get_current_admin)):
    clean_serial = machine.serial_number.strip().upper()
    existing = db.query(Machine).filter(
        func.upper(func.trim(Machine.serial_number)) == clean_serial
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Machine with this serial number already exists.")

    cust_id = machine.customer_id
    if not cust_id:
        cust_name = get_next_available_customer_name(db)
        cust = Customer(
            name=cust_name,
            company_name="Barani Hydraulics India Private Limited",
            phone="9876543210",
            address="No. 14, MGR Salai, SIDCO Industrial Estate, Guindy, Chennai, Tamil Nadu - 600032, India",
            area="Guindy",
            pincode="600032",
            city="Chennai",
            state="Tamil Nadu",
            status="Active"
        )
        db.add(cust)
        db.commit()
        db.refresh(cust)
        cust_id = cust.id

    db_machine = Machine(
        serial_number=clean_serial,
        model=machine.model,
        customer_id=cust_id
    )
    db.add(db_machine)
    db.commit()
    db.refresh(db_machine)
    return db_machine

@router.post("/engineers")
def create_engineer(engineer: EngineerCreate, db: Session = Depends(get_db), current_admin: User = Depends(get_current_admin)):
    dept = db.query(Department).filter(Department.id == engineer.department_id).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")
        
    current_count = db.query(Engineer).filter(Engineer.department_id == dept.id).count()
    if current_count >= dept.capacity:
        dept.capacity = current_count + 5
        db.commit()

    raw_name = engineer.name.strip()
    clean_base = ''.join(e for e in raw_name if e.isalnum()).lower()
    if not clean_base:
        clean_base = "engineer"
        
    base_username = clean_base
    username = base_username
    counter = 1
    while db.query(User).filter(User.username == username).first():
        counter += 1
        username = f"{base_username}{counter}"

    user = User(username=username, password_hash=get_password_hash("123"), role="ENGINEER")
    db.add(user)
    db.commit()
    db.refresh(user)

    db_engineer = Engineer(
        user_id=user.id,
        department_id=engineer.department_id,
        name=engineer.name,
        specialization=engineer.specialization,
        phone=engineer.phone,
        email=engineer.email,
        location=engineer.location or "Chennai",
        availability="Available"
    )
    db.add(db_engineer)
    db.commit()
    db.refresh(db_engineer)
    return {
        "id": db_engineer.id, 
        "name": db_engineer.name, 
        "department_id": db_engineer.department_id, 
        "specialization": db_engineer.specialization, 
        "availability": db_engineer.availability,
        "username": user.username
    }



