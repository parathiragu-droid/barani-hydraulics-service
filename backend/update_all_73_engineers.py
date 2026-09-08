from app.database import SessionLocal
from app.models.base import Engineer, Department, User
from app.auth.jwt_handler import get_password_hash

# 73 Real Indian Names mapped across the 7 departments
REAL_ENGINEERS = [
    # 1. Fabrication (10)
    ("Fabrication", "Balaji V", "balaji", "Coimbatore", "9840123457", "Frame & Welding Specialist"),
    ("Fabrication", "Rajesh Kannan", "fab_eng_2", "Chennai", "9840000002", "Sheet & Plate Fabrication"),
    ("Fabrication", "Suresh Babu", "fab_eng_3", "Madurai", "9840000003", "Structural Tank & Bracket Welding"),
    ("Fabrication", "Karthik Raja", "fab_eng_4", "Trichy", "9840000004", "Heavy Structural Frame Repair"),
    ("Fabrication", "Vignesh Kumar", "fab_eng_5", "Salem", "9840000005", "Welding Crack & Distortion Repair"),
    ("Fabrication", "Muthu Saravanan", "fab_eng_6", "Chennai", "9840000006", "Hydraulic Tank Fabrication"),
    ("Fabrication", "Ganesh Prasad", "fab_eng_7", "Coimbatore", "9840000007", "Support Structure Alignment"),
    ("Fabrication", "Dinesh Sundar", "fab_eng_8", "Madurai", "9840000008", "Bracket & Mount Welding"),
    ("Fabrication", "Sathish Kumar", "fab_eng_9", "Trichy", "9840000009", "Sheet Metal Defect Specialist"),
    ("Fabrication", "Ashok Kumar", "fab_eng_10", "Salem", "9840000010", "Frame Reinforcement & Fitting"),

    # 2. CNC Machining / Conventional (10)
    ("CNC Machining / Conventional", "Suresh Kumar", "suresh", "Madurai", "9840123459", "Shaft & Bush Machining Specialist"),
    ("CNC Machining / Conventional", "Sanjay Ragav", "cnc_eng_2", "Chennai", "9840000012", "CNC Turning & Boring Specialist"),
    ("CNC Machining / Conventional", "Saravanan Perumal", "cnc_eng_3", "Coimbatore", "9840000013", "Milling & Thread Cutting Specialist"),
    ("CNC Machining / Conventional", "Prabhu Deva", "cnc_eng_4", "Trichy", "9840000014", "Bore Diameter & Tolerance Alignment"),
    ("CNC Machining / Conventional", "Hariharan R", "cnc_eng_5", "Salem", "9840000015", "Surface Finish & Machining Error Repair"),
    ("CNC Machining / Conventional", "Muralidharan K", "cnc_eng_6", "Chennai", "9840000016", "Precision Shaft Grinding"),
    ("CNC Machining / Conventional", "Gokul Nath", "cnc_eng_7", "Coimbatore", "9840000017", "Bush Fitting & Tolerance Check"),
    ("CNC Machining / Conventional", "Naveen Kumar", "cnc_eng_8", "Madurai", "9840000018", "Drilling & Tapping Specialist"),
    ("CNC Machining / Conventional", "Aravind Swamy", "cnc_eng_9", "Trichy", "9840000019", "Conventional Lathe & Boring"),
    ("CNC Machining / Conventional", "Madhan Raj", "cnc_eng_10", "Salem", "9840000020", "Machined Part Inspection & Repair"),

    # 3. Power Pack Assembly (10)
    ("Power Pack Assembly", "Arun Kumar", "arun", "Chennai", "9840123456", "Hydraulic Power Pack & Pressure Valves"),
    ("Power Pack Assembly", "Ramesh Chandran", "power_eng_2", "Coimbatore", "9840000022", "Low Pressure & Flow Troubleshooting"),
    ("Power Pack Assembly", "Sivakumar P", "power_eng_3", "Madurai", "9840000023", "Hydraulic Pump Repair & Overhaul"),
    ("Power Pack Assembly", "Babu Shankar", "power_eng_4", "Trichy", "9840000024", "Accumulator & Filter Maintenance"),
    ("Power Pack Assembly", "Kumaran Velu", "power_eng_5", "Salem", "9840000025", "Oil Flow & Pressure Building Specialist"),
    ("Power Pack Assembly", "Logeshwaran M", "power_eng_6", "Chennai", "9840000026", "Hydraulic Valve Replacement"),
    ("Power Pack Assembly", "Kishore Kumar", "power_eng_7", "Coimbatore", "9840000027", "Power Pack Leakage & Hose Repair"),
    ("Power Pack Assembly", "Srinivasan R", "power_eng_8", "Madurai", "9840000028", "Hydraulic System Pressure Calibration"),
    ("Power Pack Assembly", "Sriram V", "power_eng_9", "Trichy", "9840000029", "Pump Noise & Cavitation Fix"),
    ("Power Pack Assembly", "Kameshwaran S", "power_eng_10", "Salem", "9840000030", "Oil Reservoir & Tank Piping"),

    # 4. Control Panel Assembly (10)
    ("Control Panel Assembly", "Praveen M", "praveen", "Chennai", "9840123460", "Panel Wiring & Relays Specialist"),
    ("Control Panel Assembly", "Venkatesh Kumar", "panel_eng_2", "Coimbatore", "9840000032", "MCB, Fuse & Circuit Protection"),
    ("Control Panel Assembly", "Ajith Kumar", "panel_eng_3", "Madurai", "9840000033", "Contactor & Power Supply Wiring"),
    ("Control Panel Assembly", "Vijay Anand", "panel_eng_4", "Trichy", "9840000034", "Control Circuit & Terminal Connections"),
    ("Control Panel Assembly", "Surya Prakash", "panel_eng_5", "Salem", "9840000035", "Loose Wiring & Short Circuit Fix"),
    ("Control Panel Assembly", "Vikram R", "panel_eng_6", "Chennai", "9840000036", "Control Panel Assembly & Layout"),
    ("Control Panel Assembly", "Kamal Nath", "panel_eng_7", "Coimbatore", "9840000037", "Switchgear & Relay Replacement"),
    ("Control Panel Assembly", "Rajinikanth M", "panel_eng_8", "Madurai", "9840000038", "Panel Power Troubleshooting"),
    ("Control Panel Assembly", "Dhanush K", "panel_eng_9", "Trichy", "9840000039", "Terminal Block Wiring Inspection"),
    ("Control Panel Assembly", "Sivakarthikeyan S", "panel_eng_10", "Salem", "9840000040", "Electrical Safety & Earthing Check"),

    # 5. Machine Assembly (10)
    ("Machine Assembly", "Jeeva R", "assembly_eng_1", "Chennai", "9840000041", "Machine Alignment & Fitting Specialist"),
    ("Machine Assembly", "Anand Kumar", "assembly_eng_2", "Coimbatore", "9840000042", "Component Fitting & Mounting"),
    ("Machine Assembly", "Rajan Babu", "assembly_eng_3", "Madurai", "9840000043", "Machine Installation & Levelling"),
    ("Machine Assembly", "Mohan Raj", "assembly_eng_4", "Trichy", "9840000044", "Vibration Reduction & Fastener Torque"),
    ("Machine Assembly", "Venkatraman P", "assembly_eng_5", "Salem", "9840000045", "Loose Assembly & Guide Alignment"),
    ("Machine Assembly", "Prasanth V", "assembly_eng_6", "Chennai", "9840000046", "Hydraulic Cylinder Mounting"),
    ("Machine Assembly", "Sudhakar M", "assembly_eng_7", "Coimbatore", "9840000047", "Sub-Assembly Integration"),
    ("Machine Assembly", "Thiyagarajan K", "assembly_eng_8", "Madurai", "9840000048", "Press Frame Assembly & Bolting"),
    ("Machine Assembly", "Kannan S", "assembly_eng_9", "Trichy", "9840000049", "Mechanical Alignment & Inspection"),
    ("Machine Assembly", "Manikandan R", "assembly_eng_10", "Salem", "9840000050", "Final Machine Commissioning"),

    # 6. Electrical Design – PLC Programs (10)
    ("Electrical Design – PLC Programs", "Karthik R", "karthik", "Chennai", "9840123458", "PLC & HMI Programming Specialist"),
    ("Electrical Design – PLC Programs", "Soundar Rajan", "plc_eng_2", "Coimbatore", "9840000052", "Ladder Logic & PLC Code Debugging"),
    ("Electrical Design – PLC Programs", "Selvakumar M", "plc_eng_3", "Madurai", "9840000053", "HMI Display & Touch Screen Alarms"),
    ("Electrical Design – PLC Programs", "Pandian K", "plc_eng_4", "Trichy", "9840000054", "Sensor Signal & Input/Output I/O"),
    ("Electrical Design – PLC Programs", "Vijayakumar S", "plc_eng_5", "Salem", "9840000055", "Automation & Control Logic Error"),
    ("Electrical Design – PLC Programs", "Jayakumar P", "plc_eng_6", "Chennai", "9840000056", "PLC Communication Fault Repair"),
    ("Electrical Design – PLC Programs", "Senthil Nathan", "plc_eng_7", "Coimbatore", "9840000057", "HMI Screen Redesign & Parameters"),
    ("Electrical Design – PLC Programs", "Murugesan V", "plc_eng_8", "Madurai", "9840000058", "Encoder & Position Control Logic"),
    ("Electrical Design – PLC Programs", "Velusamy R", "plc_eng_9", "Trichy", "9840000059", "Safety Logic & Interlock Config"),
    ("Electrical Design – PLC Programs", "Elangovan T", "plc_eng_10", "Salem", "9840000060", "VFD & Servo Drive Communication"),

    # 7. Mechanical Design (13)
    ("Mechanical Design", "Shankar Narayanan", "mech_eng_1", "Chennai", "9840000061", "Mechanical Design & CAD Specialist"),
    ("Mechanical Design", "Ramakrishnan S", "mech_eng_2", "Coimbatore", "9840000062", "Drawing Error & Dimension Correction"),
    ("Mechanical Design", "Natarajan K", "mech_eng_3", "Madurai", "9840000063", "Machine Structure Redesign & Mods"),
    ("Mechanical Design", "Thirunavukkarasu M", "mech_eng_4", "Trichy", "9840000064", "Component Dimension Validation"),
    ("Mechanical Design", "Boopathi Raj", "mech_eng_5", "Salem", "9840000065", "3D CAD Modeling & Assembly Layout"),
    ("Mechanical Design", "Loganathan P", "mech_eng_6", "Chennai", "9840000066", "Hydraulic Cylinder Design Calculation"),
    ("Mechanical Design", "Palanisamy V", "mech_eng_7", "Coimbatore", "9840000067", "Structural Stress Analysis & Design"),
    ("Mechanical Design", "Chandrasekar R", "mech_eng_8", "Madurai", "9840000068", "Drawing Modification & Engineering Change"),
    ("Mechanical Design", "Devarajan S", "mech_eng_9", "Trichy", "9840000069", "Custom Tooling & Die Mounting Design"),
    ("Mechanical Design", "Sundaram M", "mech_eng_10", "Salem", "9840000070", "BOM & Material Specs Verification"),
    ("Mechanical Design", "Anbuselvan K", "mech_eng_11", "Chennai", "9840000071", "Machine Assembly Tolerance Stackup"),
    ("Mechanical Design", "Sakthivel P", "mech_eng_12", "Coimbatore", "9840000072", "Piping Layout & Manifold Block Design"),
    ("Mechanical Design", "Saravanan K", "mech_eng_13", "Madurai", "9840000073", "Retrofit Design & Capacity Expansion")
]

def update_engineers():
    db = SessionLocal()
    try:
        updated_count = 0
        created_count = 0
        
        for dept_name, name, username, loc, phone, spec in REAL_ENGINEERS:
            dept = db.query(Department).filter(Department.name == dept_name).first()
            if not dept:
                print(f"Department '{dept_name}' not found!")
                continue

            user = db.query(User).filter(User.username == username).first()
            if not user:
                user = User(
                    username=username,
                    password_hash=get_password_hash("123"),
                    role="ENGINEER"
                )
                db.add(user)
                db.commit()
                db.refresh(user)

            eng = db.query(Engineer).filter(Engineer.user_id == user.id).first()
            if not eng:
                eng = Engineer(
                    user_id=user.id,
                    department_id=dept.id,
                    name=name,
                    specialization=spec,
                    location=loc,
                    phone=phone,
                    availability="Available"
                )
                db.add(eng)
                created_count += 1
            else:
                eng.department_id = dept.id
                eng.name = name
                eng.specialization = spec
                eng.location = loc
                eng.phone = phone
                if eng.availability is None:
                    eng.availability = "Available"
                updated_count += 1
                
        db.commit()
        total = db.query(Engineer).count()
        print(f"Successfully updated/created engineers! Created: {created_count}, Updated: {updated_count}, Total Engineers in DB: {total}")
    finally:
        db.close()

if __name__ == "__main__":
    update_engineers()
