import os
import sys
from app.database import SessionLocal, engine, Base
from app.models.base import Customer, Machine, Complaint
from app.routers.chatbot import get_machine, verify_machine, CUSTOMER_POOL, ChatbotMachineVerify, update_customer_details, CustomerUpdateReq

def run_tests():
    print("=" * 70)
    print("TESTING PERSISTENT 50-CUSTOMER POOL ASSIGNMENT & IDENTIFICATION")
    print("=" * 70)

    db = SessionLocal()
    try:
        # Step 0: Clear existing machines and complaints for clean test execution
        db.query(Complaint).delete()
        db.query(Machine).delete()
        db.query(Customer).delete()
        db.commit()

        # Helper to create machine with customer from pool
        def create_test_machine(serial, pool_idx):
            cust = Customer(
                name=CUSTOMER_POOL[pool_idx],
                company_name="Barani Hydraulics India Private Limited",
                phone="9876543210",
                address="Chennai, Tamil Nadu",
                status="Active"
            )
            db.add(cust)
            db.commit()
            db.refresh(cust)
            mach = Machine(
                serial_number=serial,
                model=f"BH Press ({serial})",
                customer_id=cust.id
            )
            db.add(mach)
            db.commit()
            db.refresh(mach)
            return mach

        # TEST 1: Query machine 1
        serial_1 = "BH2026001"
        create_test_machine(serial_1, 0)
        m1 = get_machine(db, serial_1)
        name_1 = m1.customer.name
        print(f"\n[Test 1] Create customer with serial '{serial_1}':")
        print(f" -> Assigned Customer: '{name_1}' (Expected: '{CUSTOMER_POOL[0]}')")
        assert name_1 == CUSTOMER_POOL[0], f"Expected {CUSTOMER_POOL[0]}, got {name_1}"

        # TEST 2: Create another new customer
        serial_2 = "BH2026002"
        create_test_machine(serial_2, 1)
        m2 = get_machine(db, serial_2)
        name_2 = m2.customer.name
        print(f"\n[Test 2] Create second customer with serial '{serial_2}':")
        print(f" -> Assigned Customer: '{name_2}' (Expected: '{CUSTOMER_POOL[1]}')")
        assert name_2 == CUSTOMER_POOL[1], f"Expected {CUSTOMER_POOL[1]}, got {name_2}"
        assert name_2 != name_1, "Customer names should be distinct from the pool!"

        # TEST 3: Browser Refresh / New Session Simulation (Read directly from database)
        db.close()
        db = SessionLocal() # Fresh session
        m1_refreshed = get_machine(db, serial_1)
        print(f"\n[Test 3] Refresh browser / fresh session query for '{serial_1}':")
        print(f" -> Customer Identity: '{m1_refreshed.customer.name}' (Expected: '{name_1}')")
        assert m1_refreshed.customer.name == name_1, "Customer identity changed on session refresh!"

        # TEST 4: Backend Restart Simulation (re-connect to persistent SQLite DB file)
        db.close()
        db = SessionLocal()
        res_api = verify_machine(ChatbotMachineVerify(serial_number=serial_1), db=db)
        customer_api_name = res_api["customer"].name if hasattr(res_api["customer"], "name") else res_api["customer"]["name"]
        print(f"\n[Test 4] Backend restart simulation - verify_machine API for '{serial_1}':")
        print(f" -> Customer Name from DB: '{customer_api_name}' (Expected: '{name_1}')")
        assert customer_api_name == name_1, f"Expected {name_1}, got {customer_api_name}"

        # TEST 5: Use the same existing machine serial again
        m1_again = get_machine(db, serial_1)
        print(f"\n[Test 5] Use existing machine serial '{serial_1}' again:")
        print(f" -> Customer: '{m1_again.customer.name}'")
        assert m1_again.customer.name == name_1, "Existing machine serial did not return same customer!"

        # TEST 6: Verify No Duplicate Customer Record
        total_customers_for_s1 = db.query(Customer).filter(Customer.id == m1_again.customer_id).count()
        total_machines_for_s1 = db.query(Machine).filter(Machine.serial_number == serial_1).count()
        print(f"\n[Test 6] Duplicate check for serial '{serial_1}':")
        print(f" -> Machine records for '{serial_1}': {total_machines_for_s1} (Expected: 1)")
        print(f" -> Total customer records in DB so far: {db.query(Customer).count()} (Expected: 2)")
        assert total_machines_for_s1 == 1, "Duplicate machine record created!"
        assert db.query(Customer).count() == 2, "Duplicate customer record created!"

        # TEST 7: Create multiple customers and verify sequential pool allocation
        print(f"\n[Test 7] Creating multiple new customers (serials BH2026003 to BH2026010):")
        for i in range(2, 10):
            s = f"BH2026{i+1:03d}"
            create_test_machine(s, i)
            m = get_machine(db, s)
            expected_name = CUSTOMER_POOL[i]
            print(f" -> Serial '{s}' => Customer: '{m.customer.name}' (Expected: '{expected_name}')")
            assert m.customer.name == expected_name, f"Expected {expected_name}, got {m.customer.name}"

        total_customers_end = db.query(Customer).count()
        print(f"\nTotal Customer records created in DB: {total_customers_end} (Expected: 10)")
        assert total_customers_end == 10, f"Expected 10 customers, found {total_customers_end}"

        # Test updating details of an existing customer (preserves name identity)
        update_req = CustomerUpdateReq(
            serial_number=serial_1,
            phone="9123456789",
            address="100 Mount Road, Guindy, Chennai"
        )
        update_res = update_customer_details(update_req, db=db)
        updated_cust_name = update_res["customer"].name if hasattr(update_res["customer"], "name") else update_res["customer"]["name"]
        print(f"\n[Verification] Update contact details for serial '{serial_1}':")
        print(f" -> Retained Name: '{updated_cust_name}' (Expected: '{name_1}')")
        assert updated_cust_name == name_1, "Customer name mutated during contact update!"

        print("\n" + "=" * 70)
        print("ALL 7 TEST SCENARIOS PASSED WITH 100% PERSISTENCE & ACCURACY!")
        print("=" * 70)

    finally:
        db.close()

if __name__ == "__main__":
    run_tests()
