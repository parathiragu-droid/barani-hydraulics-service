import sys
import os

# Add backend directory to sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models.base import Engineer, Complaint, Department, Customer, Machine, User
from app.utils.ai_assignment import assign_engineer_ai
from app.routers.chatbot import register_complaint
from app.schemas.base import ComplaintCreate, RejectComplaint
from app.routers.engineers import reject_complaint

def test_rejection_and_ai_reassignment():
    db = SessionLocal()
    print("--- STARTING REJECTION & AI RE-ASSIGNMENT VERIFICATION TEST ---")

    try:
        # Find or create department
        dept = db.query(Department).filter(Department.name.ilike("%Power Pack%")).first()
        if not dept:
            dept = Department(name="Power Pack Assembly Department", description="Power pack testing & assembly")
            db.add(dept)
            db.commit()
            db.refresh(dept)

        # Create two engineers in this department if they don't exist
        user_a = db.query(User).filter(User.username == "test_rej_eng_a").first()
        if not user_a:
            user_a = User(username="test_rej_eng_a", password_hash="hash", role="ENGINEER")
            db.add(user_a)
            db.commit()
            db.refresh(user_a)
        
        eng_a = db.query(Engineer).filter(Engineer.user_id == user_a.id).first()
        if not eng_a:
            eng_a = Engineer(user_id=user_a.id, department_id=dept.id, name="Rejection Test Eng A", availability="Available")
            db.add(eng_a)
            db.commit()
            db.refresh(eng_a)

        user_b = db.query(User).filter(User.username == "test_rej_eng_b").first()
        if not user_b:
            user_b = User(username="test_rej_eng_b", password_hash="hash", role="ENGINEER")
            db.add(user_b)
            db.commit()
            db.refresh(user_b)

        eng_b = db.query(Engineer).filter(Engineer.user_id == user_b.id).first()
        if not eng_b:
            eng_b = Engineer(user_id=user_b.id, department_id=dept.id, name="Rejection Test Eng B", availability="Available")
            db.add(eng_b)
            db.commit()
            db.refresh(eng_b)

        # Make sure both engineers are marked Available for testing
        eng_a.availability = "Available"
        eng_b.availability = "Available"
        db.commit()

        # Register customer and machine if needed
        cust = db.query(Customer).first()
        if not cust:
            cust = Customer(name="Test Rej Customer", company_name="Rej Client", city="Chennai", state="Tamil Nadu")
            db.add(cust)
            db.commit()
            db.refresh(cust)

        machine = db.query(Machine).first()
        if not machine:
            machine = Machine(serial_number="BHREJ202601", model="Hydraulic Power Unit", customer_id=cust.id)
            db.add(machine)
            db.commit()
            db.refresh(machine)

        # STEP 1: Register complaint forced to dept
        print("\n[STEP 1] Registering test complaint...")
        req = ComplaintCreate(
            serial_number=machine.serial_number,
            complaint_type="Power pack motor overheating",
            description="Power pack motor overheating during operation",
            department_id=dept.id,
            engineer_id=eng_a.id,
            status="Assigned",
            full_address="10, Factory Rd, Chennai, Tamil Nadu, India, 600001"
        )
        res = register_complaint(req, db)
        complaint = db.query(Complaint).filter(Complaint.complaint_number == res["complaint_number"]).first()
        
        print(f"Complaint registered: {complaint.complaint_number}")
        print(f"Initially assigned engineer: {complaint.engineer.name} (ID: {complaint.engineer_id})")
        assert complaint.engineer_id == eng_a.id or complaint.engineer_id == eng_b.id, "Expected assigned engineer"

        first_eng = complaint.engineer
        second_eng = eng_b if first_eng.id == eng_a.id else eng_a
        first_user = user_a if first_eng.id == eng_a.id else user_b
        second_user = user_b if first_eng.id == eng_a.id else user_a

        # STEP 2: First Engineer rejects complaint
        print(f"\n[STEP 2] Engineer '{first_eng.name}' rejects the complaint...")
        rej_req1 = RejectComplaint(reason="On Leave / Unavailable - Out of station")
        res1 = reject_complaint(complaint_id=complaint.id, request=rej_req1, db=db, current_user=first_user)
        
        db.refresh(complaint)
        print(f"API Response: {res1}")
        print(f"New assigned engineer: {complaint.engineer.name if complaint.engineer else 'None'} (ID: {complaint.engineer_id})")
        print(f"Status: {complaint.status}")
        print(f"Rejection Reason: {complaint.rejection_reason}")
        print(f"Rejected Engineer IDs: {complaint.rejected_engineer_ids}")

        assert res1["success"] is True, "Rejection API should return success"
        assert res1["reassigned"] is True, "Rejection should trigger auto re-assignment"
        assert complaint.engineer_id != first_eng.id, f"Engineer should be changed from {first_eng.name}"
        assert complaint.engineer.department_id == dept.id, "Reassigned engineer must be in the same department"
        assert str(first_eng.id) in complaint.rejected_engineer_ids, "Rejected engineer ID should be saved"
        print(f"[OK] STEP 2 PASSED: Complaint successfully rejected by {first_eng.name} and AI reassigned it to {complaint.engineer.name} in the same department.")

        # STEP 3: Reject until all engineers in department have rejected
        print("\n[STEP 3] Rejecting sequentially until all department engineers reject...")
        dept_eng_users = db.query(User).join(Engineer, Engineer.user_id == User.id).filter(Engineer.department_id == dept.id).all()
        
        while complaint.status == "Assigned" and complaint.engineer_id is not None:
            current_eng = complaint.engineer
            current_user = db.query(User).filter(User.id == current_eng.user_id).first()
            if not current_user:
                break
            print(f"Rejecting complaint as engineer '{current_eng.name}' (ID: {current_eng.id})...")
            rej_res = reject_complaint(
                complaint_id=complaint.id, 
                request=RejectComplaint(reason="Unavailable / Busy"), 
                db=db, 
                current_user=current_user
            )
            db.refresh(complaint)
            print(f"Result: {rej_res['message']} | Current status: {complaint.status}")

        print(f"\nFinal Complaint Status: {complaint.status}")
        print(f"Final Assigned Engineer: {complaint.engineer_id}")
        
        assert complaint.status == "Engineer Assignment Pending", "Status should update to 'Engineer Assignment Pending'"
        assert complaint.engineer_id is None, "Engineer should be cleared when all department engineers reject"
        print("[OK] STEP 3 PASSED: All department engineers rejected -> status correctly set to 'Engineer Assignment Pending'.")

        print("\n==========================================")
        print("ALL REJECTION & AI RE-ASSIGNMENT TESTS PASSED SUCCESSFULLY!")
        print("==========================================")

    finally:
        db.close()

if __name__ == "__main__":
    test_rejection_and_ai_reassignment()
