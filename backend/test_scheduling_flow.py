import sys
import unittest
from datetime import datetime, timedelta, date, time
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.database import SessionLocal, engine, Base
from seed import seed_data
from app.models.base import User, Department, Engineer, Customer, Machine, Complaint, ComplaintStatusHistory
from app.routers.admin import create_customer, create_machine, create_engineer
from app.routers.chatbot import register_complaint, schedule_visit_chatbot, ChatbotScheduleRequest
from app.routers.engineers import accept_complaint, schedule_visit, start_work, complete_work, get_my_complaints, mark_customer_not_available
from app.routers.complaints import track_complaint
from app.schemas.base import CustomerCreate, MachineCreate, EngineerCreate, ComplaintCreate, ScheduleVisit

def run_scheduling_test_suite():
    print("==================================================")
    print("STARTING BHIPL SCHEDULING & RESCHEDULING TEST SUITE")
    print("==================================================")

    # STEP 1: Fresh Database Reset & Setup
    print("\n[STEP 1] Resetting Database & Registering Customer & Machine...")
    seed_data(reset=True)
    db = SessionLocal()

    try:
        admin_user = db.query(User).filter(User.role == "ADMIN").first()
        depts = db.query(Department).all()
        dept1 = depts[0]

        # Register Engineer
        eng_req = EngineerCreate(
            name="Ramesh Kumar",
            department_id=dept1.id,
            specialization="Hydraulic Pressure",
            phone="9876543210",
            email="ramesh@barani.com",
            location="Chennai"
        )
        created_eng = create_engineer(engineer=eng_req, db=db, current_admin=admin_user)
        eng_user = db.query(User).filter(User.id == created_eng["id"]).first()
        if not eng_user:
            eng_record = db.query(Engineer).filter(Engineer.id == created_eng["id"]).first()
            eng_user = eng_record.user

        # Register Customer & Machine
        cust_req = CustomerCreate(name="Barani Client Tech", phone="9876543210", city="Chennai", state="Tamil Nadu")
        created_cust = create_customer(customer=cust_req, db=db, current_admin=admin_user)

        mach_req = MachineCreate(serial_number="BH2026099", model="BH Press 500T", customer_id=created_cust.id)
        created_mach = create_machine(machine=mach_req, db=db, current_admin=admin_user)
        print("[PASSED] Setup completed.")

        # STEP 2 & 3: Register Complaint & Proposed Service Visit
        print("\n[STEP 2 & 3] Registering Complaint via Chatbot & Initial Slot Proposal...")
        cmp_req = ComplaintCreate(
            serial_number="BH2026099",
            complaint_type="Hydraulic pressure is low",
            description="Low pressure during pressing cycle",
            phone="9876543210",
            city="Chennai",
            state="Tamil Nadu",
            full_address="123 Industrial Rd, Chennai"
        )
        cmp_res = register_complaint(request=cmp_req, db=db)
        assert cmp_res["success"] is True
        cmp_num = cmp_res["complaint_number"]
        print(f"[PASSED] Complaint registered successfully: {cmp_num}.")

        # Initial Slot Confirmation via Chatbot
        print("\n[STEP 4] Customer confirms proposed initial slot...")
        tomorrow_str = str(date.today() + timedelta(days=1))
        initial_sched_req = ChatbotScheduleRequest(
            complaint_number=cmp_num,
            visit_date=tomorrow_str,
            visit_time="10:00 AM"
        )
        sched_res = schedule_visit_chatbot(request=initial_sched_req, db=db)
        assert sched_res["success"] is True
        assert sched_res["status"] == "Visit Scheduled"
        print(f"[PASSED] Visit initial slot requested for {tomorrow_str} at 10:00 AM (Status=Visit Scheduled).")

        # STEP 5: Engineer sees the schedule in Engineer Portal view & accepts complaint
        print("\n[STEP 5] Engineer accepts complaint in Engineer Portal...")
        cmp_in_db = db.query(Complaint).filter(Complaint.complaint_number == cmp_num).first()
        accept_res = accept_complaint(complaint_id=cmp_in_db.id, db=db, current_user=cmp_in_db.engineer.user)
        assert accept_res["success"] is True
        assert accept_res["status"] == "Visit Scheduled"
        db.refresh(cmp_in_db)
        assert cmp_in_db.status == "Visit Scheduled"
        assert str(cmp_in_db.scheduled_visit_date) == tomorrow_str
        assert "10:00" in str(cmp_in_db.scheduled_visit_time)
        print(f"[PASSED] Engineer accepted complaint & sees schedule: Date={cmp_in_db.scheduled_visit_date}, Time={cmp_in_db.scheduled_visit_time}.")




        # STEP 6 & 7 & 8 & 9: Customer changes date & time (Rescheduling)
        print("\n[STEP 6 - 9] Customer chooses 'Change Date & Time' via Chatbot...")
        next_day_str = str(date.today() + timedelta(days=2))
        resched_req = ChatbotScheduleRequest(
            complaint_number=cmp_num,
            visit_date=next_day_str,
            visit_time="02:00 PM"
        )
        resched_res = schedule_visit_chatbot(request=resched_req, db=db)
        assert resched_res["success"] is True
        assert resched_res["status"] == "Visit Scheduled"

        # Verify DB updated without duplicate complaints
        cmp_count = db.query(Complaint).filter(Complaint.complaint_number == cmp_num).count()
        assert cmp_count == 1, f"Expected exactly 1 complaint, got {cmp_count}"
        db.refresh(cmp_in_db)
        assert str(cmp_in_db.scheduled_visit_date) == next_day_str
        assert "14:00" in str(cmp_in_db.scheduled_visit_time)
        print(f"[PASSED] Complaint schedule updated to {next_day_str} 02:00 PM. Complaint is NOT duplicated.")

        # STEP 10: Visit-Day Emergency: Customer selects "I'm not available today"
        print("\n[STEP 10] Emergency Rescheduling via Chatbot ('I'm not available today')...")
        day_3_str = str(date.today() + timedelta(days=3))
        emerg_resched_req = ChatbotScheduleRequest(
            complaint_number=cmp_num,
            visit_date=day_3_str,
            visit_time="11:00 AM"
        )
        emerg_res = schedule_visit_chatbot(request=emerg_resched_req, db=db)
        assert emerg_res["success"] is True
        db.refresh(cmp_in_db)
        assert str(cmp_in_db.scheduled_visit_date) == day_3_str
        assert "11:00" in str(cmp_in_db.scheduled_visit_time)
        print(f"[PASSED] Emergency reschedule saved: Date={cmp_in_db.scheduled_visit_date}, Time={cmp_in_db.scheduled_visit_time}.")

        # STEP 11: Engineer reaches location & customer is unavailable -> "Customer Not Available"
        print("\n[STEP 11] Engineer reaches location and marks 'Customer Not Available'...")
        assigned_eng_user = cmp_in_db.engineer.user
        not_avail_res = mark_customer_not_available(complaint_id=cmp_in_db.id, db=db, current_user=assigned_eng_user)
        assert not_avail_res["success"] is True
        assert not_avail_res["status"] == "Customer Not Available"

        
        db.refresh(cmp_in_db)
        assert cmp_in_db.status == "Customer Not Available"
        assert cmp_in_db.status not in ["Completed", "Closed"], "Complaint should NOT be completed or closed"
        print("[PASSED] Visit marked as Customer Not Available. Complaint remains open.")

        # STEP 12: Customer tracks and reschedules again via Chatbot
        print("\n[STEP 12] Customer tracks complaint and reschedules again after 'Customer Not Available'...")
        tracked_cmp = track_complaint(query=cmp_num, db=db)
        assert tracked_cmp.status == "Customer Not Available"

        day_4_str = str(date.today() + timedelta(days=4))
        final_resched_req = ChatbotScheduleRequest(
            complaint_number=cmp_num,
            visit_date=day_4_str,
            visit_time="10:00 AM"
        )
        final_resched_res = schedule_visit_chatbot(request=final_resched_req, db=db)
        assert final_resched_res["success"] is True
        assert final_resched_res["status"] == "Visit Scheduled"

        db.refresh(cmp_in_db)
        assert cmp_in_db.status == "Visit Scheduled"
        assert str(cmp_in_db.scheduled_visit_date) == day_4_str
        print(f"[PASSED] Re-rescheduled successfully to {day_4_str} 10:00 AM.")

        # STEP 13: Past Date Validation Check
        print("\n[STEP 13] Testing Past Visit Date Validation in Chatbot...")
        past_date_str = str(date.today() - timedelta(days=2))
        past_req = ChatbotScheduleRequest(
            complaint_number=cmp_num,
            visit_date=past_date_str,
            visit_time="10:00 AM"
        )
        try:
            schedule_visit_chatbot(request=past_req, db=db)
            assert False, "Expected HTTP 400 for past visit date"
        except HTTPException as e:
            assert e.status_code == 400
            assert "past" in e.detail.lower()
            print(f"[PASSED] Past visit date correctly rejected: '{e.detail}'.")

        # STEP 14: Invalid Date/Time Check
        print("\n[STEP 14] Testing Invalid Date/Time Validation...")
        invalid_req = ChatbotScheduleRequest(
            complaint_number=cmp_num,
            visit_date="INVALID_DATE_STRING",
            visit_time="INVALID_TIME"
        )
        try:
            schedule_visit_chatbot(request=invalid_req, db=db)
            assert False, "Expected HTTP 400 for invalid date"
        except HTTPException as e:
            assert e.status_code == 400
            print(f"[PASSED] Invalid date format correctly rejected: '{e.detail}'.")

        print("\n==================================================")
        print("ALL SCHEDULING & RESCHEDULING TEST SCENARIOS PASSED!")
        print("==================================================")

    finally:
        db.close()

if __name__ == "__main__":
    run_scheduling_test_suite()
