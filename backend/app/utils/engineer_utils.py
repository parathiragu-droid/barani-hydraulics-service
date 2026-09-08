from sqlalchemy.orm import Session
from app.models.base import Engineer, Complaint

def sync_engineer_availability(db: Session, engineer_id: int):
    """
    Dynamically updates engineer's availability based on their active workload.
    If the engineer has active assigned complaints, availability becomes 'Busy'.
    If no active complaints exist, availability becomes 'Available'.
    """
    if not engineer_id:
        return
    engineer = db.query(Engineer).filter(Engineer.id == engineer_id).first()
    if not engineer:
        return
    
    active_count = db.query(Complaint).filter(
        Complaint.engineer_id == engineer_id,
        Complaint.status.notin_(["Completed", "Closed"])
    ).count()

    if active_count > 0:
        engineer.availability = "Busy"
    else:
        engineer.availability = "Available"
    
    db.commit()
