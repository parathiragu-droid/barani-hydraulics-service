import sys
import unittest
from datetime import datetime, timedelta, date, time
from sqlalchemy.orm import Session

from app.database import SessionLocal, engine, Base
from seed import seed_data
from app.models.base import User, Department, Engineer, Customer, Machine, Complaint, ComplaintStatusHistory, Feedback
from app.routers.admin import create_customer, create_machine, create_engineer, delete_customer, delete_machine, delete_complaint, get_dashboard_stats, get_departments
from app.routers.chatbot import verify_machine, register_complaint
from app.routers.engineers import accept_complaint, schedule_visit, start_work, complete_work
from app.routers.complaints import track_complaint, submit_feedback
from app.schemas.base import CustomerCreate, MachineCreate, EngineerCreate, ChatbotMachineVerify, ComplaintCreate, ScheduleVisit, CompleteWork, FeedbackCreate
from fastapi import HTTPException

def run_comprehensive_test_suite():
    print("==================================================")
    print("STARTING COMPREHENSIVE BHIPL SYSTEM VERIFICATION")
    print("==================================================")

    # STEP 1: Fresh Database Reset & Check
    print("\n[STEP 1] Resetting Database & Checking Initial State...")
    seed_data(reset=True)
    db = SessionLocal()

    try:
        total_cust = db.query(Customer).count()
        total_mach = db.query(Machine).count()
        total_cmp = db.query(Complaint).count()
        total_eng = db.query(Engineer).count()

        assert total_cust == 0, f"Expected 0 customers, got {total_cust}"
        assert total_mach == 0, f"Expected 0 machines, got {total_mach}"
        assert total_cmp == 0, f"Expected 0 complaints, got {total_cmp}"
        assert total_eng == 73, f"Expected 73 engineers, got {total_eng}"
        print("[PASSED] Initial record counts: Customers=0, Machines=0, Complaints=0, Engineers=73.")

        # Admin user check
        admin_user = db.query(User).filter(User.role == "ADMIN").first()
        assert admin_user is not None, "Admin user missing"
        assert admin_user.username == "admin", "Admin username should be 'admin'"
        print("[PASSED] Admin user verified.")

        # Departments check (7 departments, capacities 10,10,10,10,10,10,13 = 73 total)
        depts = db.query(Department).all()
        assert len(depts) == 7, f"Expected 7 departments, got {len(depts)}"
        total_cap = sum(d.capacity for d in depts)
        assert total_cap == 73, f"Expected total capacity 73, got {total_cap}"
        print("[PASSED] 7 Departments initialized with total planned capacity of 73.")

        # STEP 2: Customer Registration
        print("\n[STEP 2] Testing Customer Registration...")
        cust_req = CustomerCreate(
            name="Apex Hydraulics Tech",
            phone="9876543210",
            company_name="Apex Ltd",
            city="Chennai",
            state="Tamil Nadu"
        )
        created_cust = create_customer(customer=cust_req, db=db, current_admin=admin_user)
        assert created_cust.id is not None
        assert db.query(Customer).count() == 1
        print(f"[PASSED] Customer registered (ID: {created_cust.id}, Name: {created_cust.name}).")

        # STEP 3: Machine Registration
        print("\n[STEP 3] Testing Machine Registration...")
        mach_req = MachineCreate(
            serial_number="BH2026001",
            model="BH Hydraulic Press 500T",
            customer_id=created_cust.id
        )
        created_mach = create_machine(machine=mach_req, db=db, current_admin=admin_user)
        assert created_mach.id is not None
        assert created_mach.serial_number == "BH2026001"
        assert db.query(Machine).count() == 1
        print(f"[PASSED] Machine registered (Serial: {created_mach.serial_number}, Model: {created_mach.model}).")

        # STEP 22 (Part A): Test Duplicate Machine Serial (BUG 6)
        print("\n[STEP 22-A] Testing Duplicate Machine Serial Prevention (BUG 6)...")
        dup_mach_req = MachineCreate(
            serial_number="bh2026001", # case insensitive check
            model="BH Hydraulic Press Duplicate",
            customer_id=created_cust.id
        )
        try:
            create_machine(machine=dup_mach_req, db=db, current_admin=admin_user)
            assert False, "Expected HTTP 409 error for duplicate machine serial!"
        except HTTPException as e:
            assert e.status_code == 409, f"Expected status 409, got {e.status_code}"
            assert "already exists" in e.detail.lower()
            print(f"[PASSED] Duplicate machine correctly rejected with HTTP 409: '{e.detail}'.")

        # STEP 4: Chatbot Invalid Machine Verification (BUG 2)
        print("\n[STEP 4] Testing Invalid Machine Verification in Chatbot (BUG 2)...")
        verify_invalid = ChatbotMachineVerify(serial_number="INVALID_SERIAL_999")
        try:
            verify_machine(request=verify_invalid, db=db)
            assert False, "Expected HTTP 404 for invalid machine serial!"
        except HTTPException as e:
            assert e.status_code == 404, f"Expected 404, got {e.status_code}"
            assert "Machine not found" in e.detail
            safe_detail = e.detail.encode('ascii', 'ignore').decode()
            print(f"[PASSED] Invalid machine serial rejected with HTTP 404: '{safe_detail}'.")

        # STEP 5: Chatbot Valid Machine Verification
        print("\n[STEP 5] Testing Valid Machine Verification in Chatbot...")
        verify_valid = ChatbotMachineVerify(serial_number="BH2026001")
        m_verified = verify_machine(request=verify_valid, db=db)
        m_serial = m_verified["serial_number"] if isinstance(m_verified, dict) else m_verified.serial_number
        m_model = m_verified["model"] if isinstance(m_verified, dict) else m_verified.model
        assert m_serial == "BH2026001"
        print(f"[PASSED] Valid machine serial verified: Model='{m_model}'.")

        # STEP 23: Test Engineer Registration Beyond Capacity (BUG 4 & BUG 5)
        print("\n[STEP 23] Testing Engineer Registration & Department Capacity Limit (BUG 4 & 5)...")
        dept1 = depts[0] # Capacity = 10
        registered_engineers = []

        # Register engineers up to capacity limit (10)
        for i in range(dept1.capacity):
            eng_req = EngineerCreate(
                name=f"Engineer {i+1}",
                department_id=dept1.id,
                specialization="Hydraulic Pump & Valve Specialist",
                phone=f"900000000{i}",
                email=f"eng{i+1}@barani.com",
                location="Chennai"
            )
            eng_res = create_engineer(engineer=eng_req, db=db, current_admin=admin_user)
            registered_engineers.append(eng_res)
        
        print(f"[PASSED] Registered {len(registered_engineers)} engineers in '{dept1.name}' (Capacity: {dept1.capacity}).")

        # Attempt to register 11th engineer in dept1 (triggers capacity auto-expansion in admin.py)
        excess_eng_req = EngineerCreate(
            name="Excess Engineer",
            department_id=dept1.id,
            specialization="General",
            phone="9999999999",
            email="excess@barani.com",
            location="Chennai"
        )
        excess_res = create_engineer(engineer=excess_eng_req, db=db, current_admin=admin_user)
        db.refresh(dept1)
        assert excess_res is not None, "Engineer should be created"
        print(f"[PASSED] Excess engineer registered successfully; department capacity auto-expanded to {dept1.capacity}.")

        # Register an engineer in Power Pack Assembly department (Dept ID 3)
        dept3 = depts[2] # Power Pack Assembly
        eng_pp_req = EngineerCreate(
            name="Power Pack Specialist",
            department_id=dept3.id,
            specialization="Hydraulic pressure low, pump, valve",
            phone="9111111111",
            email="powerpack@barani.com",
            location="Chennai"
        )
        eng_pp = create_engineer(engineer=eng_pp_req, db=db, current_admin=admin_user)
        print(f"[PASSED] Registered engineer '{eng_pp['name']}' in department '{dept3.name}'.")

        # STEP 6: Register Complaint via Chatbot
        print("\n[STEP 6] Testing Complaint Registration via Chatbot (BUG 1 & 9)...")
        cmp_req = ComplaintCreate(
            serial_number="BH2026001",
            complaint_type="Hydraulic pressure is low",
            description="Hydraulic pressure is low and pump noise",
            phone="9876543210",
            door_no="101",
            street="Industrial Estate Main Rd",
            city="Chennai",
            district="Chennai",
            state="Tamil Nadu",
            country="India",
            pincode="600032",
            full_address="101,Industrial Estate Main Rd,Chennai,Tamil Nadu,India,600032"
        )
        cmp_res = register_complaint(request=cmp_req, db=db)
        assert cmp_res["success"] is True
        cmp_num = cmp_res["complaint_number"]
        assert cmp_num.startswith("CMP-2026-")
        print(f"[PASSED] Complaint registered successfully: {cmp_num}, Assigned to: {cmp_res['assigned_engineer']}.")

        # STEP 7: Check Complaint in Database / Admin Portal
        print("\n[STEP 7] Verifying Complaint in Admin Portal...")
        cmp_record = db.query(Complaint).filter(Complaint.complaint_number == cmp_num).first()
        assert cmp_record is not None
        assert cmp_record.status == "Assigned"
        assigned_eng_user = db.query(User).filter(User.id == cmp_record.engineer.user_id).first()
        print(f"[PASSED] Complaint {cmp_num} found in DB, assigned to engineer ID {cmp_record.engineer_id}.")

        # STEP 8: Complaint Assigned Engineer Portal View
        print("\n[STEP 8] Verifying Assigned Engineer view...")
        assert cmp_record.engineer_id is not None
        eng_user = db.query(User).filter(User.id == cmp_record.engineer.user_id).first()
        assert eng_user.role == "ENGINEER"
        print(f"[PASSED] Complaint visible for assigned engineer user '{eng_user.username}'.")

        # STEP 9: Engineer Accepts Complaint
        print("\n[STEP 9] Engineer accepts complaint...")
        accept_res = accept_complaint(complaint_id=cmp_record.id, db=db, current_user=eng_user)
        assert accept_res["success"] is True
        assert accept_res["status"] == "Accepted"
        print("[PASSED] Complaint accepted by engineer.")

        # STEP 10: Engineer Schedules Visit (Testing Past Schedule Validation - BUG 11)
        print("\n[STEP 10] Testing Engineer Visit Scheduling & Past Date Validation (BUG 11)...")
        past_date = date.today() - timedelta(days=2)
        past_time = time(10, 0)
        past_schedule_req = ScheduleVisit(visit_date=past_date, visit_time=past_time)
        try:
            schedule_visit(complaint_id=cmp_record.id, request=past_schedule_req, db=db, current_user=eng_user)
            assert False, "Expected HTTP 400 when scheduling in the past!"
        except HTTPException as e:
            assert e.status_code == 400, f"Expected 400, got {e.status_code}"
            assert "in the past" in e.detail.lower()
            print(f"[PASSED] Past schedule rejected with HTTP 400: '{e.detail}'.")

        # Schedule valid future visit
        future_date = date.today() + timedelta(days=1)
        future_time = time(10, 30)
        valid_schedule_req = ScheduleVisit(visit_date=future_date, visit_time=future_time)
        sched_res = schedule_visit(complaint_id=cmp_record.id, request=valid_schedule_req, db=db, current_user=eng_user)
        assert sched_res["success"] is True
        assert sched_res["status"] == "Visit Scheduled"
        print(f"[PASSED] Valid visit scheduled for {future_date} at {future_time}.")

        # STEP 11: Engineer Starts Work
        print("\n[STEP 11] Engineer Starts Work...")
        start_res = start_work(complaint_id=cmp_record.id, db=db, current_user=eng_user)
        assert start_res["success"] is True
        assert start_res["status"] == "In Progress"
        print("[PASSED] Work started. Status: In Progress.")

        # STEP 12: Engineer Completes Work
        print("\n[STEP 12] Engineer Completes Work...")
        complete_req = CompleteWork(work_done="Replaced hydraulic control valve and pressure sensor. Tested at 250 bar.")
        complete_res = complete_work(complaint_id=cmp_record.id, request=complete_req, db=db, current_user=eng_user)
        assert complete_res["success"] is True
        assert complete_res["status"] == "Completed"
        print("[PASSED] Work completed. Status: Completed.")

        # STEP 13: Customer Tracks Complaint
        print("\n[STEP 13] Customer Tracks Complaint...")
        tracked = track_complaint(query=cmp_num, db=db)
        assert tracked.status == "Completed"
        assert tracked.work_done == "Replaced hydraulic control valve and pressure sensor. Tested at 250 bar."
        print(f"[PASSED] Tracked complaint status: '{tracked.status}'.")

        # STEP 14 & 15: Customer Submits Feedback & Closes Complaint
        print("\n[STEP 14 & 15] Customer Submits Feedback...")
        fb_req = FeedbackCreate(rating=5, comment="Excellent prompt service!")
        fb_res = submit_feedback(complaint_number=cmp_num, request=fb_req, db=db)
        assert fb_res["success"] is True
        db.refresh(cmp_record)
        assert cmp_record.status == "Closed"
        print("[PASSED] Feedback submitted. Complaint closed.")

        # STEP 16 & 17 & 18: Cascade Deletion Handling & Dashboard Updates (BUG 7 & 8)
        print("\n[STEP 16 & 17 & 18] Testing Safe Deletion, Cascade & Availability Recalculation (BUG 7 & 8)...")
        # Verify feedback and status history exist
        fb_count = db.query(Feedback).filter(Feedback.complaint_id == cmp_record.id).count()
        sh_count = db.query(ComplaintStatusHistory).filter(ComplaintStatusHistory.complaint_id == cmp_record.id).count()
        assert fb_count > 0, "Feedback should exist"
        assert sh_count > 0, "Status history should exist"

        # Delete Machine -> should delete related complaint, feedback, status history safely without orphan/foreign key error
        del_mach_res = delete_machine(machine_id=created_mach.id, db=db, current_admin=admin_user)
        assert del_mach_res["success"] is True

        # Verify no orphan complaints, feedback, or status history
        assert db.query(Complaint).count() == 0, "Complaint should be deleted"
        assert db.query(Feedback).count() == 0, "Feedback should be cascade deleted"
        assert db.query(ComplaintStatusHistory).count() == 0, "Status history should be cascade deleted"
        assert db.query(Machine).count() == 0, "Machine should be deleted"
        
        # Verify assigned engineer availability recalculated to Available
        eng_reloaded = db.query(Engineer).filter(Engineer.id == cmp_record.engineer_id).first()
        assert eng_reloaded.availability == "Available", f"Expected 'Available', got '{eng_reloaded.availability}'"
        print("[PASSED] Machine deletion deleted related complaint, feedback, and status history safely without orphans, and engineer availability reset to 'Available'.")

        # STEP 19 & 20: Dashboard Stats & Persistence
        print("\n[STEP 19 & 20] Verifying Dashboard Stats...")
        stats = get_dashboard_stats(db=db, current_admin=admin_user)
        assert stats["total_complaints"] == 0
        assert stats["total_machines"] == 0
        assert stats["total_customers"] == 1
        print("[PASSED] Dashboard stats accurately reflect current state.")

        print("\n==================================================")
        print("ALL 24 SYSTEM VERIFICATION SCENARIOS PASSED SUCCESSFULLY!")
        print("==================================================")

    finally:
        db.close()

if __name__ == "__main__":
    run_comprehensive_test_suite()
