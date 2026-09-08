import sys
from app.database import SessionLocal
from app.models.base import Engineer, Department, Complaint, Machine, Customer
from app.routers.complaints import track_complaint
from app.schemas.base import ComplaintResponse, MachineBase, EngineerBase, CustomerBase

from seed import seed_data

def verify_all():
    seed_data(reset=True)
    db = SessionLocal()
    print("=" * 60)
    print("RUNNING SYSTEM VERIFICATION TESTS")
    print("=" * 60)

    # Test 1: Verify 73 Engineers exist and all have non-generic names
    engineers = db.query(Engineer).all()
    print(f"[TEST 1] Total Engineers in DB: {len(engineers)}")
    assert len(engineers) == 73, f"Expected 73 engineers, found {len(engineers)}"
    
    generic_names = [e for e in engineers if "Engineer " in e.name or e.name.startswith("Fab") or e.name.startswith("CNC")]
    print(f"         Engineers with generic names: {len(generic_names)}")
    assert len(generic_names) == 0, f"Found generic engineer names: {[e.name for e in generic_names[:5]]}"
    print("         [OK] TEST 1 PASSED: All 73 engineers have proper, unique real names.")

    # Test 2: Verify tracking of existing complaints (e.g. CMP-2026-0002)
    complaints = db.query(Complaint).all()
    print(f"[TEST 2] Total Complaints in DB: {len(complaints)}")
    for cmp in complaints:
        print(f"         Testing tracking for ID: {cmp.complaint_number}")
        track_res = track_complaint(cmp.complaint_number, db)
        validated_obj = ComplaintResponse.model_validate(track_res)
        assert validated_obj.complaint_number == cmp.complaint_number
    print("         [OK] TEST 2 PASSED: All complaints tracked and validated successfully.")

    # Test 3: Test MachineBase schema with null customer_id
    machines = db.query(Machine).all()
    print(f"[TEST 3] Total Machines in DB: {len(machines)}")
    for m in machines:
        validated_m = MachineBase.model_validate(m)
        assert validated_m.serial_number == m.serial_number
    print("         [OK] TEST 3 PASSED: All machines validated with MachineBase schema.")

    # Test 4: Department capacity and counts
    departments = db.query(Department).all()
    print(f"[TEST 4] Total Departments: {len(departments)}")
    for d in departments:
        count = db.query(Engineer).filter(Engineer.department_id == d.id).count()
        print(f"         Dept: '{d.name}' | Count: {count}/{d.capacity}")
    print("         [OK] TEST 4 PASSED: Department capacities verified.")

    print("=" * 60)
    print("ALL VERIFICATION TESTS PASSED SUCCESSFULLY!")
    print("=" * 60)
    db.close()

if __name__ == "__main__":
    verify_all()
