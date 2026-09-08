from app.database import SessionLocal
from app.models.base import Complaint
from app.routers.chatbot import register_complaint
from app.schemas.base import ComplaintCreate
from seed import seed_data

seed_data(reset=False)
db = SessionLocal()
print("--- TESTING ALL ADDRESS FLOW CASES ---")

# TEST A: Valid Pincode -> Location selection -> Door No + Street Address -> Service Location
reqA = ComplaintCreate(
    serial_number="BH2026001",
    complaint_type="Hydraulic pump is not working",
    door_no="21",
    street="Sendiruppu",
    area="Kuttalam",
    city="Kuttalam",
    district="Nagapattinam",
    state="Tamil Nadu",
    country="India",
    pincode="609801",
    full_address="Door No: 21\nStreet Address: Sendiruppu\nArea: Kuttalam\nDistrict: Nagapattinam\nState: Tamil Nadu\nCountry: India\nPincode: 609801"
)
resA = register_complaint(reqA, db)
cA = db.query(Complaint).filter(Complaint.complaint_number == resA["complaint_number"]).first()
print("\n[Case A] Valid Pincode result:")
print(cA.full_address)
assert "Door No: 21" in cA.full_address
assert "Street Address: Sendiruppu" in cA.full_address
assert "Pincode: 609801" in cA.full_address
print("[OK] Case A passed!")

# TEST C: Skip Pincode -> Manual address entry
reqC = ComplaintCreate(
    serial_number="BH2026002",
    complaint_type="Machine is not working",
    door_no="55",
    street="Bypass Road",
    city="Coimbatore",
    district="Coimbatore",
    state="Tamil Nadu",
    country="India",
    pincode=None,
    full_address="Door No: 55\nStreet Address: Bypass Road\nCity: Coimbatore\nDistrict: Coimbatore\nState: Tamil Nadu\nCountry: India"
)
resC = register_complaint(reqC, db)
cC = db.query(Complaint).filter(Complaint.complaint_number == resC["complaint_number"]).first()
print("\n[Case C] Skip Pincode result:")
print(cC.full_address)
assert "Door No: 55" in cC.full_address
assert cC.pincode is None
print("[OK] Case C passed!")

# TEST D & E: Direct address entry without Pincode
reqE = ComplaintCreate(
    serial_number="BH2026003",
    complaint_type="PLC is showing an error",
    door_no="100",
    street="Industrial Estate",
    city="Hosur",
    district="Krishnagiri",
    state="Tamil Nadu",
    country="India",
    pincode=None,
    full_address="Door No: 100\nStreet Address: Industrial Estate\nCity: Hosur\nDistrict: Krishnagiri\nState: Tamil Nadu\nCountry: India"
)
resE = register_complaint(reqE, db)
cE = db.query(Complaint).filter(Complaint.complaint_number == resE["complaint_number"]).first()
print("\n[Case E] Direct address entry result:")
print(cE.full_address)
assert "Door No: 100" in cE.full_address
assert cE.pincode is None
print("[OK] Case E passed!")

db.close()
print("\n==========================================")
print("ALL ADDRESS FLOW TEST CASES PASSED!")
print("==========================================")
