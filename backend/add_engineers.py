from app.database import SessionLocal
from app.models.base import User, Department, Engineer
from app.auth.jwt_handler import get_password_hash

db = SessionLocal()

departments = db.query(Department).all()

for dept in departments:
    current_count = db.query(Engineer).filter(Engineer.department_id == dept.id).count()
    needed = 20 - current_count
    
    if needed > 0:
        for i in range(needed):
            # Clean up department name for username
            clean_name = ''.join(e for e in dept.name if e.isalnum())
            username = f"eng_{clean_name.lower()}_{i}"
            name = f"Engineer {dept.name} {i+1}"
            
            # Check if user already exists
            user = db.query(User).filter(User.username == username).first()
            if not user:
                user = User(username=username, password_hash=get_password_hash("eng123"), role="ENGINEER")
                db.add(user)
                db.commit()
                db.refresh(user)
                
            eng = Engineer(
                user_id=user.id,
                department_id=dept.id,
                name=name,
                specialization=f"{dept.name} Specialist",
                location="Chennai",
                availability="Available"
            )
            db.add(eng)
        
db.commit()
print("Engineers added successfully")
db.close()
