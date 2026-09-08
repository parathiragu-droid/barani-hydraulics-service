from pydantic import BaseModel, Field
from typing import Optional, List, Union, Any
from datetime import datetime, date, time

# --- Auth Schemas ---
class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    user_id: int

class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[str] = None

class UserLogin(BaseModel):
    username: str
    password: str

# --- Chatbot / Complaint Registration ---
class ChatbotMachineVerify(BaseModel):
    serial_number: str

class ComplaintAnalyze(BaseModel):
    complaint_type: str
    description: Optional[str] = None
    serial_number: Optional[str] = None

class CustomerCreate(BaseModel):
    name: str
    phone: Optional[str] = None
    company_name: Optional[str] = None
    address: Optional[str] = None
    area: Optional[str] = None
    pincode: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None

class MachineCreate(BaseModel):
    serial_number: str
    model: str
    customer_id: Optional[int] = None

class EngineerCreate(BaseModel):
    name: str
    department_id: int
    specialization: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    location: Optional[str] = "Chennai"

class ComplaintCreate(BaseModel):
    serial_number: str
    complaint_type: Optional[str] = None
    description: Optional[str] = None
    
    # Pre-calculated assignment
    department_id: Optional[int] = None
    engineer_id: Optional[int] = None
    status: Optional[str] = None
    assignment_reason: Optional[str] = None
    matching_skills: Optional[str] = None
    ai_confidence_score: Optional[Union[str, float, int]] = None
    reschedule_reason: Optional[str] = None

    # AI Image Analysis Fields
    image_reference: Optional[str] = None
    ai_detected_problem: Optional[str] = None
    ai_detected_department: Optional[str] = None
    ai_severity: Optional[str] = None
    ai_confidence: Optional[str] = None
    ai_analysis_summary: Optional[str] = None

    # Scheduled visit fields
    scheduled_visit_date: Optional[str] = None
    scheduled_visit_time: Optional[str] = None

    # Optional legacy string
    location: Optional[str] = None

    # Customer Info Fields
    customer_name: Optional[str] = None
    company_name: Optional[str] = None
    phone: Optional[str] = None
    door_no: Optional[str] = None
    street: Optional[str] = None
    city: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    area: Optional[str] = None
    pincode: Optional[str] = None
    full_address: Optional[str] = None

class TrackComplaint(BaseModel):
    complaint_number: str

class ServiceCoverageBase(BaseModel):
    state: str
    city: str
    area: Optional[str] = None
    pincode_prefix: Optional[str] = None
    is_serviceable: bool

    class Config:
        from_attributes = True

# --- Output Schemas (Responses) ---

class DepartmentBase(BaseModel):
    id: int
    name: str
    description: Optional[str] = None

    class Config:
        from_attributes = True

class EngineerBase(BaseModel):
    id: int
    name: str
    phone: Optional[str] = None
    department_id: Optional[int] = None
    specialization: Optional[str] = None
    availability: Optional[str] = None
    email: Optional[str] = None
    location: Optional[str] = None

    class Config:
        from_attributes = True

class CustomerBase(BaseModel):
    id: int
    name: str
    phone: Optional[str] = None
    company_name: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    address: Optional[str] = None
    area: Optional[str] = None
    pincode: Optional[str] = None
    email: Optional[str] = None

    class Config:
        from_attributes = True

class MachineBase(BaseModel):
    id: int
    serial_number: str
    model: str
    customer_id: Optional[int] = None
    customer: Optional[CustomerBase] = None

    class Config:
        from_attributes = True

class RepairHistoryItem(BaseModel):
    complaint_number: str
    date: Optional[str] = None
    issue: Optional[str] = None
    department: Optional[str] = None
    engineer: Optional[str] = None
    work_done: Optional[str] = None
    status: str

class MachineVerifyResponse(BaseModel):
    id: Optional[int] = None
    serial_number: str
    model: str
    machine_type: Optional[str] = None
    installation_date: Optional[str] = None
    warranty_status: Optional[str] = None
    customer: Optional[CustomerBase] = None
    repair_history: List[RepairHistoryItem] = []

class ComplaintResponse(BaseModel):
    id: int
    complaint_number: str
    complaint_type: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    door_no: Optional[str] = None
    street: Optional[str] = None
    city: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    area: Optional[str] = None
    pincode: Optional[str] = None
    full_address: Optional[str] = None
    status: str
    created_at: datetime
    work_done: Optional[str] = None
    machine: Optional[MachineBase] = None
    customer: Optional[CustomerBase] = None
    engineer: Optional[EngineerBase] = None
    department: Optional[DepartmentBase] = None
    scheduled_visit_date: Optional[date] = None
    scheduled_visit_time: Optional[time] = None
    assignment_reason: Optional[str] = None
    matching_skills: Optional[str] = None
    ai_confidence_score: Optional[Union[str, float, int]] = None
    rejection_reason: Optional[str] = None
    rejected_engineer_ids: Optional[str] = None
    reschedule_reason: Optional[str] = None

    # AI Image Analysis Metadata
    image_reference: Optional[str] = None
    ai_detected_problem: Optional[str] = None
    ai_detected_department: Optional[str] = None
    ai_severity: Optional[str] = None
    ai_confidence: Optional[str] = None
    ai_analysis_summary: Optional[str] = None

    class Config:
        from_attributes = True

# --- AI Image Analysis Schema ---
class ImageAnalysisResponse(BaseModel):
    machine_identified: bool = True
    component: Optional[str] = None
    problem_detected: str
    problem_category: Optional[str] = "Hydraulic Issue"
    visible_damage: List[str] = []
    severity: str = "Medium" # Low, Medium, High, Critical
    department: str = "Power Pack Assembly"
    confidence: float = 0.85
    confidence_level: str = "High" # High, Medium, Low
    explanation: str
    image_reference: Optional[str] = None
    department_id: Optional[int] = None
    assigned_engineer_id: Optional[int] = None
    assigned_engineer_name: Optional[str] = None
    assignment_reason: Optional[str] = None
    matching_skills: Optional[str] = None


# --- Engineer Actions ---
class ScheduleVisit(BaseModel):
    visit_date: date
    visit_time: time

class CompleteWork(BaseModel):
    work_done: str

class RejectComplaint(BaseModel):
    reason: str

class ReassignEngineerRequest(BaseModel):
    engineer_id: int

# --- Feedback ---
class FeedbackCreate(BaseModel):
    rating: int
    comment: Optional[str] = None

class DashboardStats(BaseModel):
    total_complaints: int
    new_complaints: int
    accepted_complaints: int
    visit_scheduled: int
    in_progress: int
    completed: int
    closed: int
    total_customers: int
    total_machines: int
    available_engineers: int
