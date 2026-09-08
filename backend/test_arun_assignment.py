from app.database import SessionLocal
from app.models.base import Complaint, Engineer, User
from app.routers.chatbot import register_complaint
from app.schemas.base import ComplaintCreate

db = SessionLocal()
print("Registering Fabrication complaint...")
req = ComplaintCreate(
    serial_number="BH2026001",
    complaint_type="Welding joint is broken",
    description="Welding joint is broken on machine frame",
    door_no="12",
    street="Factory Road",
    city="Chennai",
    district="Chennai",
    state="Tamil Nadu",
    country="India",
    pincode="600001",
    full_address="Door No: 12\nStreet: Factory Road\nCity: Chennai\nDistrict: Chennai\nState: Tamil Nadu\nCountry: India\nPIN Code: 600001"
)
res = register_complaint(req, db)
c = db.query(Complaint).filter(Complaint.complaint_number == res["complaint_number"]).first()
print(f"Complaint Registered: {c.complaint_number}")
print(f"Issue: {c.complaint_type}")
print(f"Department: {c.department.name}")
print(f"Assigned Engineer: {c.engineer.name} (Username: {c.engineer.user.username if c.engineer and c.engineer.user else 'No User'})")

# Fetch complaints for arun
arun_user = db.query(User).filter(User.username == "arun").first()
arun_eng = db.query(Engineer).filter(Engineer.user_id == arun_user.id).first()
arun_complaints = db.query(Complaint).filter(Complaint.engineer_id == arun_eng.id, Complaint.status.notin_(["Completed", "Closed"])).all()
print(f"\nActive complaints in Arun's Engineer Portal ({len(arun_complaints)}):")
for ac in arun_complaints:
    print(f"  - {ac.complaint_number}: {ac.complaint_type} (Status: {ac.status})")

db.close()
