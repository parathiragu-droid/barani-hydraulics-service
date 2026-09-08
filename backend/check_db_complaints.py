from app.database import SessionLocal
from app.models.base import Complaint, Engineer, User, Department

db = SessionLocal()
complaints = db.query(Complaint).all()
print(f"Total complaints in DB: {len(complaints)}")

for c in complaints:
    eng_name = c.engineer.name if c.engineer else "Unassigned"
    eng_user = c.engineer.user.username if c.engineer and c.engineer.user else "No User"
    dept_name = c.department.name if c.department else "No Dept"
    print(f"ID: {c.complaint_number} | Issue: '{c.complaint_type}' | Dept: '{dept_name}' | Engineer: '{eng_name}' (username: '{eng_user}') | Status: '{c.status}'")

db.close()
