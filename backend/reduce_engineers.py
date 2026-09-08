from app.database import SessionLocal
from app.models.base import Engineer, Department, Complaint

db = SessionLocal()
departments = db.query(Department).all()

for dept in departments:
    # Get all engineers for this department
    engineers = db.query(Engineer).filter(Engineer.department_id == dept.id).all()
    
    # If there are more than 10 engineers, we need to delete the excess
    if len(engineers) > 10:
        # Keep the first 10, delete the rest
        to_delete = engineers[10:]
        for eng in to_delete:
            # Reassign any complaints they have to the first engineer in this department to avoid foreign key constraints failing
            complaints = db.query(Complaint).filter(Complaint.engineer_id == eng.id).all()
            for comp in complaints:
                comp.engineer_id = engineers[0].id
                comp.assignment_reason = "Reassigned automatically after engineer cleanup"
            
            db.delete(eng)

db.commit()
print("Successfully reduced engineers to exactly 10 per department.")
db.close()
