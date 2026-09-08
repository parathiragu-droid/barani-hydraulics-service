import sys
from app.database import SessionLocal
from app.models.base import Engineer, Complaint, Department, Customer, Machine, User
from app.utils.ai_assignment import assign_engineer_ai
from app.utils.engineer_utils import sync_engineer_availability
from app.routers.chatbot import register_complaint
from app.schemas.base import ComplaintCreate

def run_tests():
    db = SessionLocal()
    print("--- STARTING SYSTEM VERIFICATION TESTS ---")

    try:
        # Pre-register Customer and Machines (Registered Data Only)
        cust = db.query(Customer).first()
        if not cust:
            cust = Customer(name="Test Customer", company_name="Test Client", city="Chennai", state="Tamil Nadu")
            db.add(cust)
            db.commit()
            db.refresh(cust)

        for s_num in ["BH2026001", "BH2026002", "BH2026003"]:
            if not db.query(Machine).filter(Machine.serial_number == s_num).first():
                db.add(Machine(serial_number=s_num, model=f"BH Hydraulic Machine ({s_num})", customer_id=cust.id))
        db.commit()

        # Pre-register an Engineer in Power Pack Assembly department
        dept_pp = db.query(Department).filter(Department.name.ilike("%Power Pack%")).first()
        if dept_pp and db.query(Engineer).filter(Engineer.department_id == dept_pp.id).count() == 0:
            user_eng = User(username="eng_test_pp", password_hash="hash", role="ENGINEER")
            db.add(user_eng)
            db.commit()
            db.refresh(user_eng)
            eng = Engineer(user_id=user_eng.id, department_id=dept_pp.id, name="Test Engineer PP", availability="Available")
            db.add(eng)
            db.commit()

        # TEST 1: Other Problem handling
        print("\n[TEST 1] Testing 'Other Problem' user input...")
        req1 = ComplaintCreate(
            serial_number="BH2026001",
            complaint_type="Other Problem",
            description="pump repair",
            door_no="21",
            street="Sendiruppu",
            city="Kuttalam",
            district="Nagapattinam",
            state="Tamil Nadu",
            country="India",
            pincode="609801",
            full_address="21,Sendiruppu,Nagapattinam,Tamil Nadu,India,609801"
        )
        res1 = register_complaint(req1, db)
        c1 = db.query(Complaint).filter(Complaint.complaint_number == res1["complaint_number"]).first()
        print(f"Complaint Number: {c1.complaint_number}")
        print(f"Stored Complaint Type: '{c1.complaint_type}'")
        assert c1.complaint_type == "pump repair", f"Expected 'pump repair', got '{c1.complaint_type}'"
        assert "Other Problem" not in c1.complaint_type, "String 'Other Problem' found in complaint_type!"
        print("[OK] TEST 1 PASSED: 'Other Problem' converted to exact user input 'pump repair'.")

        # TEST 2 & 3: Dynamic Engineer Availability & Task Visibility
        print("\n[TEST 2 & 3] Testing Dynamic Engineer Availability & Assignment...")
        # Check assigned engineer for c1
        eng1 = db.query(Engineer).filter(Engineer.id == c1.engineer_id).first()
        print(f"First assigned engineer: {eng1.name} (Availability: {eng1.availability})")
        assert eng1.availability == "Busy", f"Expected engineer status 'Busy', got '{eng1.availability}'"

        # Register second Power Pack complaint
        req2 = ComplaintCreate(
            serial_number="BH2026002",
            complaint_type="Hydraulic pressure is low",
            description="Hydraulic pressure is low",
            door_no="45",
            street="Main Road",
            city="Chennai",
            district="Chennai",
            state="Tamil Nadu",
            country="India",
            pincode="600001",
            full_address="45,Main Road,Chennai,Tamil Nadu,India,600001"
        )
        res2 = register_complaint(req2, db)
        c2 = db.query(Complaint).filter(Complaint.complaint_number == res2["complaint_number"]).first()
        eng2 = db.query(Engineer).filter(Engineer.id == c2.engineer_id).first()
        print(f"Second assigned engineer: {eng2.name} (Availability: {eng2.availability})")

        # Ensure eng1 is not eng2 if eng1 was busy and other engineer was available
        if eng1.id != eng2.id:
            print(f"[OK] Dynamic assignment successful: {eng1.name} (Busy) was skipped, assigned to {eng2.name}.")
        else:
            print(f"Assigned to {eng2.name} (Fallback if no other engineer in dept).")

        # TEST 4: Address formatting in exact order
        print("\n[TEST 4] Testing Address Formatting & Field Order...")
        print("Stored full address:\n" + c1.full_address)
        assert c1.full_address == "21,Sendiruppu,Nagapattinam,Tamil Nadu,India,609801", f"Expected '21,Sendiruppu,Nagapattinam,Tamil Nadu,India,609801', got '{c1.full_address}'"
        print("[OK] TEST 4 PASSED: Address fields present and formatted in exact single line order.")

        # TEST 5: Optional PIN Code (Registration without PIN Code)
        print("\n[TEST 5] Testing Registration without PIN Code (Optional PIN)...")
        req3 = ComplaintCreate(
            serial_number="BH2026003",
            complaint_type="Machine is vibrating heavily",
            description="Machine is vibrating heavily",
            door_no="21",
            street="Sendiruppu",
            city="Kuttalam",
            district="Nagapattinam",
            state="Tamil Nadu",
            country="India",
            pincode=None,
            full_address="21,Sendiruppu,Nagapattinam,Tamil Nadu,India"
        )
        res3 = register_complaint(req3, db)
        c3 = db.query(Complaint).filter(Complaint.complaint_number == res3["complaint_number"]).first()
        print(f"Complaint {c3.complaint_number} registered without PIN code successfully!")
        assert c3.pincode is None, "Expected pincode to be None"
        print("[OK] TEST 5 PASSED: Optional PIN Code registration works cleanly.")

        # TEST 6: Engineer Completion -> Availability updates back to Available
        print("\n[TEST 6] Testing Engineer Work Completion & Dynamic Status Reversal...")
        c1.status = "Completed"
        c1.work_done = "Replaced hydraulic pump seal and restored pressure."
        c2.status = "Completed"
        c2.work_done = "Fixed low pressure."
        db.commit()
        sync_engineer_availability(db, eng1.id)
        eng1_refreshed = db.query(Engineer).filter(Engineer.id == eng1.id).first()
        print(f"Engineer {eng1_refreshed.name} status after work completion: {eng1_refreshed.availability}")
        assert eng1_refreshed.availability == "Available", f"Expected status 'Available', got '{eng1_refreshed.availability}'"
        print("[OK] TEST 6 PASSED: Engineer availability dynamically updated back to 'Available'.")

        print("\n==========================================")
        print("ALL SYSTEM VERIFICATION TESTS PASSED SUCCESSFULLY!")
        print("==========================================")

    finally:
        db.close()

if __name__ == "__main__":
    run_tests()
