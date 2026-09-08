import random
from app.database import SessionLocal
from app.models.base import Engineer, Department

db = SessionLocal()

first_names = [
    "Rajesh", "Suresh", "Karthik", "Muthu", "Ganesh", "Vignesh", "Prakash", "Dinesh", 
    "Sathish", "Ashok", "Sanjay", "Saravanan", "Prabhu", "Balaji", "Hari", "Murali",
    "Gokul", "Naveen", "Aravind", "Madhan", "Ramesh", "Siva", "Babu", "Mani", "Kumaran",
    "Logesh", "Kishore", "Srinivasan", "Sriram", "Kamesh", "Venkatesh", "Ajith", "Vijay",
    "Surya", "Vikram", "Kamal", "Rajnikanth", "Dhanush", "Siva Karthikeyan", "Jeeva",
    "Anand", "Rajan", "Mohan", "Venkat", "Prasanth", "Sudhakar", "Thiyagu", "Kannan"
]

last_names = ["K", "S", "M", "R", "P", "V", "A", "N", "T", "G", "C", "D", "B", "L"]

engineers = db.query(Engineer).filter(Engineer.name.like("Engineer%")).all()

for eng in engineers:
    new_name = f"{random.choice(first_names)} {random.choice(last_names)}."
    eng.name = new_name
    
    # Update specialization to be more descriptive of the problems they solve
    dept = db.query(Department).filter(Department.id == eng.department_id).first()
    if dept:
        # Pick 2-3 random keywords from the department's keywords to show as "Handles Problems"
        keywords = [k.strip() for k in dept.keywords.split(',')]
        random.shuffle(keywords)
        handles = ", ".join(keywords[:3])
        eng.specialization = handles

db.commit()
print(f"Updated names and problem specializations for {len(engineers)} engineers.")
db.close()
