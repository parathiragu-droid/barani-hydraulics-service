from app.database import SessionLocal
from app.models.base import User
from app.auth.jwt_handler import get_password_hash

def update_passwords():
    db = SessionLocal()
    try:
        engineers = db.query(User).filter(User.role == "ENGINEER").all()
        new_hash = get_password_hash("123")
        for u in engineers:
            u.password_hash = new_hash
        db.commit()
        print(f"Successfully updated {len(engineers)} engineer passwords to '123' in DB.")
    finally:
        db.close()

if __name__ == "__main__":
    update_passwords()
