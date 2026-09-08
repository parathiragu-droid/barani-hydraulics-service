import os
from sqlalchemy.orm import Session
from datetime import date, datetime
from app.database import engine, Base, SessionLocal
from app.models.base import User, Department, Engineer, Customer, Machine, Complaint, ServiceCoverage, ComplaintStatusHistory
from app.auth.jwt_handler import get_password_hash

def seed_data(reset=False):
    if reset:
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        if reset:
            db.query(ComplaintStatusHistory).delete()
            db.query(Complaint).delete()
            db.query(Machine).delete()
            db.query(Customer).delete()
            db.query(Engineer).delete()
            db.query(User).filter(User.role != "ADMIN").delete()
            db.commit()

        # 1. Admin User
        admin_pwd_hash = get_password_hash("admin123")
        admin = db.query(User).filter(User.username == "admin").first()
        if not admin:
            admin = User(username="admin", password_hash=admin_pwd_hash, role="ADMIN")
            db.add(admin)
            db.commit()
        else:
            admin.password_hash = admin_pwd_hash
            db.commit()

        # 2. 7 Departments with Capacity Structure (Total Capacity = 73)
        departments_data = [
            {
                "name": "Fabrication",
                "capacity": 10,
                "keywords": "frame, structure, welding, weld, fabrication, sheet, plate, tank, bracket, support, crack, bend, broken frame, fabricated structure"
            },
            {
                "name": "CNC Machining / Conventional",
                "capacity": 10,
                "keywords": "shaft, bush, machining, turning, milling, drilling, bore, boring, thread, diameter, tolerance, surface finish, machined part, machining error"
            },
            {
                "name": "Power Pack Assembly",
                "capacity": 10,
                "keywords": "hydraulic pressure, low pressure, pressure not building, pump, hydraulic pump, power pack, oil flow, valve, hydraulic valve, filter, accumulator, hydraulic unit, hydraulic system"
            },
            {
                "name": "Control Panel Assembly",
                "capacity": 10,
                "keywords": "control panel, panel, wiring, wire, terminal, relay, contactor, MCB, fuse, panel power, control circuit, loose wiring, panel connection"
            },
            {
                "name": "Machine Assembly",
                "capacity": 10,
                "keywords": "assembly, machine alignment, fitting, mounting, loose part, component fitting, machine installation, vibration, alignment, assembly problem"
            },
            {
                "name": "Electrical Design – PLC Programs",
                "capacity": 10,
                "keywords": "PLC, HMI, PLC error, HMI error, PLC program, HMI program, programming, ladder, ladder logic, logic, alarm, input/output, I/O, sensor signal, automation, control logic, communication error, PLC communication"
            },
            {
                "name": "Mechanical Design",
                "capacity": 13,
                "keywords": "drawing, design, CAD, dimensions, modification, redesign, drawing error, component design, mechanical drawing, design change, dimension issue, drawing modification"
            }
        ]

        for dept in departments_data:
            existing = db.query(Department).filter(Department.name == dept["name"]).first()
            if not existing:
                db.add(Department(name=dept["name"], capacity=dept["capacity"], keywords=dept["keywords"]))
            else:
                existing.capacity = dept["capacity"]
                existing.keywords = dept["keywords"]
        db.commit()

        # 3. Service Coverage
        coverage_data = [
            {"state": "Tamil Nadu", "city": "Chennai", "is_serviceable": True},
            {"state": "Tamil Nadu", "city": "Coimbatore", "is_serviceable": True},
            {"state": "Tamil Nadu", "city": "Madurai", "is_serviceable": True},
            {"state": "Tamil Nadu", "city": "Trichy", "is_serviceable": True},
            {"state": "Karnataka", "city": "Bangalore", "is_serviceable": True},
            {"state": "Kerala", "city": "Kochi", "is_serviceable": False}
        ]

        for cov in coverage_data:
            existing_cov = db.query(ServiceCoverage).filter(
                ServiceCoverage.state == cov["state"], 
                ServiceCoverage.city == cov["city"]
            ).first()
            if not existing_cov:
                db.add(ServiceCoverage(state=cov["state"], city=cov["city"], is_serviceable=cov["is_serviceable"]))
            else:
                existing_cov.is_serviceable = cov["is_serviceable"]
        db.commit()

        # 4. Seed 73 Available Engineers across the 7 Departments with Real Names
        from update_all_73_engineers import REAL_ENGINEERS
        eng_pwd_hash = get_password_hash("123")

        for dept_name, eng_name, username, location, phone, spec in REAL_ENGINEERS:
            dept = db.query(Department).filter(Department.name == dept_name).first()
            if not dept:
                continue

            user = db.query(User).filter(User.username == username).first()
            if not user:
                user = User(
                    username=username,
                    password_hash=eng_pwd_hash,
                    role="ENGINEER"
                )
                db.add(user)
                db.commit()
                db.refresh(user)
            else:
                user.password_hash = eng_pwd_hash

            eng = db.query(Engineer).filter(Engineer.user_id == user.id).first()
            if not eng:
                eng = Engineer(
                    user_id=user.id,
                    department_id=dept.id,
                    name=eng_name,
                    specialization=spec,
                    location=location,
                    phone=phone,
                    availability="Available"
                )
                db.add(eng)
            else:
                eng.department_id = dept.id
                eng.name = eng_name
                eng.specialization = spec
                eng.location = location
                eng.phone = phone
                if reset:
                    eng.availability = "Available"
        db.commit()

        # 5. Seed Demo Customers and Machines if they do not exist (e.g. non-reset initial run)
        if not reset and not db.query(Machine).filter(Machine.serial_number == "BH2026001").first():
            demo_cust1 = Customer(
                name="Arun Kumar",
                company_name="Barani Hydraulics India Private Limited",
                phone="9876543210",
                address="No. 14, MGR Salai, SIDCO Industrial Estate, Guindy, Chennai, Tamil Nadu - 600032, India",
                area="Guindy",
                pincode="600032",
                city="Chennai",
                state="Tamil Nadu",
                status="Active"
            )
            demo_cust2 = Customer(
                name="Karthik Raj",
                company_name="Barani Hydraulics India Private Limited",
                phone="9876543211",
                address="Door No. 10/237, Pollachi Main Road, Eachanari, Coimbatore, Tamil Nadu - 641021, India",
                area="Eachanari",
                pincode="641021",
                city="Coimbatore",
                state="Tamil Nadu",
                status="Active"
            )
            demo_cust3 = Customer(
                name="Vignesh Kumar",
                company_name="Barani Hydraulics India Private Limited",
                phone="9876543212",
                address="Plot No. 85, 3rd Cross Street, Ambattur Industrial Estate, Chennai, Tamil Nadu - 600058, India",
                area="Ambattur",
                pincode="600058",
                city="Chennai",
                state="Tamil Nadu",
                status="Active"
            )
            db.add_all([demo_cust1, demo_cust2, demo_cust3])
            db.commit()
            db.refresh(demo_cust1)
            db.refresh(demo_cust2)
            db.refresh(demo_cust3)

            demo_mach1 = Machine(
                serial_number="BH2026001",
                model="BH-500T Heavy Hydraulic Press",
                machine_type="Hydraulic Press",
                installation_date=date(2024, 1, 15),
                warranty_start_date=date(2024, 1, 15),
                warranty_end_date=date(2027, 1, 15),
                customer_id=demo_cust1.id
            )
            demo_mach2 = Machine(
                serial_number="BH2026002",
                model="BH-300T Precision Hydraulic Press",
                machine_type="Hydraulic Press",
                installation_date=date(2024, 6, 10),
                warranty_start_date=date(2024, 6, 10),
                warranty_end_date=date(2027, 6, 10),
                customer_id=demo_cust2.id
            )
            demo_mach3 = Machine(
                serial_number="BH2026003",
                model="BH-200T High Speed Press",
                machine_type="Hydraulic Press",
                installation_date=date(2025, 2, 1),
                warranty_start_date=date(2025, 2, 1),
                warranty_end_date=date(2028, 2, 1),
                customer_id=demo_cust3.id
            )
            db.add_all([demo_mach1, demo_mach2, demo_mach3])
            db.commit()
            db.refresh(demo_mach1)
            db.refresh(demo_mach2)
            db.refresh(demo_mach3)

            # Add previous completed repair history for BH2026001
            power_dept = db.query(Department).filter(Department.name.ilike("%Power Pack%")).first()
            arun_eng = db.query(Engineer).filter(Engineer.name == "Arun Kumar").first()
            
            past_cmp = Complaint(
                complaint_number="CMP-2025-0012",
                customer_id=demo_cust1.id,
                machine_id=demo_mach1.id,
                complaint_type="Hydraulic pressure is low",
                description="Hydraulic pressure was dropping during high-tonnage cycle",
                department_id=power_dept.id if power_dept else None,
                engineer_id=arun_eng.id if arun_eng else None,
                status="Closed",
                created_at=datetime(2025, 8, 10, 10, 30),
                completed_at=datetime(2025, 8, 11, 16, 0),
                closed_at=datetime(2025, 8, 12, 11, 0),
                work_done="Replaced hydraulic control valve seal and recalibrated power pack to 250 bar.",
                full_address=demo_cust1.address,
                city=demo_cust1.city,
                state=demo_cust1.state,
                pincode=demo_cust1.pincode
            )
            db.add(past_cmp)
            db.commit()

        print(f"System Initialized: 7 Departments created, {len(REAL_ENGINEERS)} Engineers seeded (Available).")
    finally:
        db.close()

if __name__ == "__main__":
    seed_data(reset=False)

