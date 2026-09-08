from app.database import SessionLocal
from app.models.base import Customer, Machine
from app.routers.chatbot import verify_machine, update_customer_details, CustomerUpdateReq, ChatbotMachineVerify
from app.schemas.base import CustomerBase
from seed import seed_data

seed_data(reset=False)
db = SessionLocal()

print("==========================================")
print("TESTING CUSTOMER & COMPANY NAME & UPDATE FLOW")
print("==========================================")

# 1. Test verify_machine returns realistic Customer Name and Company Name
serial = "BH2026001"
res = verify_machine(ChatbotMachineVerify(serial_number=serial), db)
print("\n[Step 1] Verify Machine Result:")
print("Customer Name:", res["customer"].name)
print("Company Name:", res["customer"].company_name)

assert res["customer"].company_name == "Barani Hydraulics India Private Limited"
assert not res["customer"].name.startswith("Customer (")
assert res["customer"].name != "Barani Valued Client"
print("[OK] Step 1 passed! Dynamic Customer Name and Barani Hydraulics India Private Limited set.")

# 2. Test verify_machine with another serial number gets a distinct realistic name
serial2 = "BH2026002"
res2 = verify_machine(ChatbotMachineVerify(serial_number=serial2), db)
print("\n[Step 2] Verify Machine 2 Result:")
print("Customer Name 2:", res2["customer"].name)
print("Company Name 2:", res2["customer"].company_name)

assert res2["customer"].company_name == "Barani Hydraulics India Private Limited"
assert res2["customer"].name != res["customer"].name # Distinct per serial
print("[OK] Step 2 passed! Serial 2 gets a distinct realistic customer name.")

# 3. Test Update Customer Details API
update_req = CustomerUpdateReq(
    serial_number=serial,
    phone="9876543210",
    address="12 Cross Street, Gandhipuram, Chennai, Tamil Nadu - 641001",
    area="Gandhipuram",
    pincode="641001"
)
update_res = update_customer_details(update_req, db)
print("\n[Step 3] Customer Update API Result:")
print("Message:", update_res["message"])
print("Updated Phone:", update_res["customer"].phone)
print("Updated Address:", update_res["customer"].address)

assert update_res["success"] == True
assert update_res["customer"].phone == "9876543210"
assert "Gandhipuram" in update_res["customer"].address
print("[OK] Step 3 passed! Customer details updated in database.")

db.close()
print("\n==========================================")
print("ALL CUSTOMER & COMPANY UPDATE TESTS PASSED!")
print("==========================================")
