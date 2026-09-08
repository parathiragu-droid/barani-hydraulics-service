from sqlalchemy import Column, Integer, String, Boolean, DateTime, Date, Time, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False) # 'ADMIN' or 'ENGINEER'

class Department(Base):
    __tablename__ = "departments"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(String(255))
    capacity = Column(Integer, default=10)
    keywords = Column(Text)
    symptoms = Column(Text)
    related_components = Column(Text)
    is_active = Column(Boolean, default=True)

    engineers = relationship("Engineer", back_populates="department")
    complaints = relationship("Complaint", back_populates="department")

class Engineer(Base):
    __tablename__ = "engineers"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    department_id = Column(Integer, ForeignKey("departments.id"))
    name = Column(String(100), nullable=False)
    phone = Column(String(20))
    email = Column(String(100))
    specialization = Column(String(100))
    location = Column(String(100))
    service_areas = Column(Text, nullable=True) # comma separated list of locations
    experience_years = Column(Integer, default=0)
    availability = Column(String(20), default="Available") # Available, Busy, Inactive
    
    user = relationship("User")
    department = relationship("Department", back_populates="engineers")
    complaints = relationship("Complaint", back_populates="engineer")
    feedback = relationship("Feedback", back_populates="engineer")
    skills = relationship("EngineerSkill", back_populates="engineer")
    availability_logs = relationship("EngineerAvailability", back_populates="engineer")

class EngineerSkill(Base):
    __tablename__ = "engineer_skills"
    id = Column(Integer, primary_key=True, index=True)
    engineer_id = Column(Integer, ForeignKey("engineers.id"))
    skill_name = Column(String(100), nullable=False)
    proficiency_level = Column(String(50))

    engineer = relationship("Engineer", back_populates="skills")

class EngineerAvailability(Base):
    __tablename__ = "engineer_availability"
    id = Column(Integer, primary_key=True, index=True)
    engineer_id = Column(Integer, ForeignKey("engineers.id"))
    date = Column(Date, nullable=False)
    status = Column(String(20), default="Available")

    engineer = relationship("Engineer", back_populates="availability_logs")

class Customer(Base):
    __tablename__ = "customers"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    company_name = Column(String(100))
    phone = Column(String(20))
    email = Column(String(100))
    address = Column(Text)
    area = Column(String(100), nullable=True)
    pincode = Column(String(20), nullable=True)
    city = Column(String(50))
    state = Column(String(50))
    status = Column(String(20), default="Active")

    machines = relationship("Machine", back_populates="customer")
    complaints = relationship("Complaint", back_populates="customer")

class Machine(Base):
    __tablename__ = "machines"
    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"))
    serial_number = Column(String(50), unique=True, index=True, nullable=False)
    model = Column(String(100))
    machine_type = Column(String(100))
    installation_date = Column(Date)
    warranty_start_date = Column(Date)
    warranty_end_date = Column(Date)
    status = Column(String(20), default="Active")

    customer = relationship("Customer", back_populates="machines")
    complaints = relationship("Complaint", back_populates="machine")

class Complaint(Base):
    __tablename__ = "complaints"
    id = Column(Integer, primary_key=True, index=True)
    complaint_number = Column(String(50), unique=True, index=True, nullable=False)
    customer_id = Column(Integer, ForeignKey("customers.id"))
    machine_id = Column(Integer, ForeignKey("machines.id"))
    complaint_type = Column(String(100))
    description = Column(Text)
    
    # Location Details
    location = Column(String(100)) # legacy or simple summary
    door_no = Column(String(50), nullable=True)
    street = Column(String(200), nullable=True)
    city = Column(String(50), nullable=True)
    district = Column(String(100), nullable=True)
    state = Column(String(50), nullable=True)
    country = Column(String(100), default="India")
    area = Column(String(100), nullable=True)
    pincode = Column(String(20), nullable=True)
    full_address = Column(Text)

    # Assignment Details
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    secondary_department_ids = Column(String(255), nullable=True) # comma separated IDs
    engineer_id = Column(Integer, ForeignKey("engineers.id"), nullable=True)
    priority = Column(String(20), default="Medium")
    assignment_reason = Column(Text, nullable=True)
    matching_skills = Column(Text, nullable=True)
    ai_confidence_score = Column(String(50), nullable=True)
    rejection_reason = Column(Text, nullable=True)
    rejected_engineer_ids = Column(String(255), nullable=True) # comma-separated IDs of engineers who rejected
    reschedule_reason = Column(String(255), nullable=True)
    
    # AI Image Analysis Metadata
    image_reference = Column(String(500), nullable=True)
    ai_detected_problem = Column(String(255), nullable=True)
    ai_detected_department = Column(String(100), nullable=True)
    ai_severity = Column(String(50), nullable=True)
    ai_confidence = Column(String(50), nullable=True)
    ai_analysis_summary = Column(Text, nullable=True)
    
    status = Column(String(50), default="New") # New, Service Coverage Review, Accepted, Visit Scheduled, In Progress, Completed, Closed, Engineer Assignment Pending
    
    created_at = Column(DateTime, default=datetime.utcnow)
    accepted_at = Column(DateTime, nullable=True)
    scheduled_visit_date = Column(Date, nullable=True)
    scheduled_visit_time = Column(Time, nullable=True)
    work_started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    closed_at = Column(DateTime, nullable=True)
    work_done = Column(Text, nullable=True)

    customer = relationship("Customer", back_populates="complaints")
    machine = relationship("Machine", back_populates="complaints")
    department = relationship("Department", back_populates="complaints")
    engineer = relationship("Engineer", back_populates="complaints")
    status_history = relationship("ComplaintStatusHistory", back_populates="complaint", cascade="all, delete-orphan")
    feedback = relationship("Feedback", back_populates="complaint", cascade="all, delete-orphan")

class ComplaintStatusHistory(Base):
    __tablename__ = "complaint_status_history"
    id = Column(Integer, primary_key=True, index=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id"))
    old_status = Column(String(50))
    new_status = Column(String(50))
    changed_by = Column(Integer, ForeignKey("users.id"), nullable=True) # Null for automated chatbot changes
    changed_at = Column(DateTime, default=datetime.utcnow)

    complaint = relationship("Complaint", back_populates="status_history")
    user = relationship("User")

class Feedback(Base):
    __tablename__ = "feedback"
    id = Column(Integer, primary_key=True, index=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id"), unique=True)
    customer_id = Column(Integer, ForeignKey("customers.id"))
    engineer_id = Column(Integer, ForeignKey("engineers.id"))
    rating = Column(Integer, nullable=False)
    comment = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    complaint = relationship("Complaint")
    customer = relationship("Customer")
    engineer = relationship("Engineer", back_populates="feedback")

class ServiceCoverage(Base):
    __tablename__ = "service_coverage"
    id = Column(Integer, primary_key=True, index=True)
    state = Column(String(100), nullable=False)
    city = Column(String(100), nullable=False)
    area = Column(String(100))
    pincode_prefix = Column(String(20))
    is_serviceable = Column(Boolean, default=True)

class SystemSettings(Base):
    __tablename__ = "system_settings"
    id = Column(Integer, primary_key=True, index=True)
    setting_key = Column(String(100), unique=True, index=True, nullable=False)
    setting_value = Column(Text)
