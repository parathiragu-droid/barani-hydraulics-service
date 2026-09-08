from sqlalchemy.orm import Session
from app.models.base import Engineer, Complaint
from typing import Optional, List

def assign_engineer_ai(
    db: Session, 
    department_id: Optional[int], 
    complaint_type: str, 
    description: str, 
    location: str = "",
    exclude_engineer_ids: Optional[List[int]] = None
):
    """
    AI-assisted heuristic matching to find the best available engineer in the identified department.
    Returns: dict with engineer_id, engineer_name, reason, matching_skills, confidence_score, status
    """
    if not department_id:
        return {
            "engineer_id": None,
            "engineer_name": None,
            "status": "Engineer Assignment Pending",
            "reason": "Department not identified. Sent for Admin Review.",
            "matching_skills": None,
            "confidence_score": "Low"
        }

    # Strict department filtering: ONLY engineers belonging to the identified department
    department_engineers = db.query(Engineer).filter(Engineer.department_id == department_id).all()

    # Exclude specific engineer IDs if requested (e.g. engineers who rejected this complaint)
    if exclude_engineer_ids:
        exclude_set = set(exclude_engineer_ids)
        department_engineers = [eng for eng in department_engineers if eng.id not in exclude_set]

    if not department_engineers:
        return {
            "engineer_id": None,
            "engineer_name": None,
            "status": "Engineer Assignment Pending",
            "reason": "No other available engineer in the identified department. Sent for Admin Review.",
            "matching_skills": None,
            "confidence_score": "Low"
        }

    # Filter available engineers in the department
    available_engineers = [eng for eng in department_engineers if eng.availability == "Available"]

    if available_engineers:
        candidate_engineers = available_engineers
    else:
        # Fallback to engineer with minimum active complaints in department if all are marked Busy
        workload_map = []
        for eng in department_engineers:
            active_cnt = db.query(Complaint).filter(
                Complaint.engineer_id == eng.id,
                Complaint.status.notin_(["Completed", "Closed"])
            ).count()
            workload_map.append((eng, active_cnt))
        workload_map.sort(key=lambda x: x[1])
        min_cnt = workload_map[0][1]
        candidate_engineers = [eng for eng, cnt in workload_map if cnt == min_cnt]

    best_engineer = None
    best_score = -1
    best_reason = ""
    best_matching_skills = ""
    
    complaint_text = f"{complaint_type} {description}".lower() if description else complaint_type.lower()
    
    import re
    c_words = set(re.findall(r'\b\w+\b', complaint_text.lower()))

    for eng in candidate_engineers:
        score = 0
        matching_skills = []
        reason_parts = []
        
        # 1. Technical skill match & complaint/problem relevance (Max 40 - Highest Priority)
        skill_score = 0
        if eng.specialization:
            spec_words = set(re.findall(r'\b\w+\b', eng.specialization.lower()))
            spec_words.discard('and')
            if spec_words & c_words:
                skill_score += 20
                matching_skills.append(str(eng.specialization))
            
        for skill in eng.skills:
            skill_words = set(re.findall(r'\b\w+\b', str(skill.skill_name).lower()))
            skill_words.discard('and')
            if skill_words & c_words:
                skill_score += 20
                matching_skills.append(str(skill.skill_name))
                
        skill_score = min(skill_score, 40)
        score += skill_score
        if skill_score > 0:
            reason_parts.append(f"has relevant experience in {', '.join(matching_skills)}")
            
        # 2. Location match (Max 20, if location provided)
        if location:
            loc_score = 0
            if eng.location and location.lower() in str(eng.location).lower():
                loc_score = 20
            elif eng.service_areas and location.lower() in str(eng.service_areas).lower():
                loc_score = 20
            score += loc_score
            if loc_score > 0:
                reason_parts.append("covers the service location")
            
        # 3. Workload (Max 20, subtract 2 per active complaint)
        active_complaints = db.query(Complaint).filter(
            Complaint.engineer_id == eng.id,
            Complaint.status.notin_(["Completed", "Closed"])
        ).count()
        
        workload_score = max(0, 20 - (active_complaints * 2))
        score += workload_score
        if active_complaints == 0:
            reason_parts.append("has low current workload")
        elif active_complaints < 3:
            reason_parts.append("has manageable workload")
            
        # 4. Experience (Max 10)
        exp = eng.experience_years or 0
        score += min(exp * 2, 10)
        
        if score > best_score:
            best_score = score
            best_engineer = eng
            best_matching_skills = ", ".join(matching_skills) if matching_skills else (str(eng.specialization) if eng.specialization else "General")
            
            if reason_parts:
                best_reason = f"Selected based on: {', '.join(reason_parts)}."
            else:
                best_reason = f"Assigned suitable engineer from {eng.department.name if eng.department else 'department'}."

    if not best_engineer:
        return {
            "engineer_id": None,
            "engineer_name": None,
            "status": "Engineer Assignment Pending",
            "reason": "No suitable engineer available in the department.",
            "matching_skills": None,
            "confidence_score": "Low"
        }

    confidence = "High" if best_score >= 30 else ("Medium" if best_score >= 15 else "Low")

    return {
        "engineer_id": int(best_engineer.id) if best_engineer.id is not None else None,
        "engineer_name": str(best_engineer.name),
        "status": "Assigned",
        "reason": best_reason,
        "matching_skills": best_matching_skills,
        "confidence_score": confidence
    }
