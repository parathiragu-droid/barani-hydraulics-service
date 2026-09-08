import re
from sqlalchemy.orm import Session
from app.models.base import Department

def is_meaningful_complaint(text: str) -> bool:
    """
    Validates if a complaint description is meaningful and not random gibberish.
    """
    if not text:
        return False
    trimmed = text.strip()
    if len(trimmed) < 3:
        return False
    
    lower = trimmed.lower()
    
    # Check for common keyboard mashing patterns
    mashing_patterns = ['asdf', 'qwer', 'zxcv', 'hjkl', 'dfgh', 'ghjk', 'vbnm', '1234', '0987', 'hjbd', 'bgb']
    for pattern in mashing_patterns:
        if pattern in lower:
            return False
            
    # Check for repeated same characters (e.g. aaaaaaa, hhhhhh)
    if re.search(r'(.)\1{3,}', lower):
        return False

    # Check for long consonant sequence without vowels in a single unspaced word
    if ' ' not in trimmed:
        if not re.search(r'[aeiouy]', lower):
            return False
        if re.search(r'[bcdfghjklmnpqrstvwxz]{5,}', lower):
            return False

    return True

PREDEFINED_MAPPING = {
    "Machine is not working": "Machine Assembly",
    "Machine is making abnormal noise": "Machine Assembly",
    "Machine is vibrating heavily": "Machine Assembly",
    "Hydraulic pressure is low": "Power Pack Assembly",
    "Hydraulic oil is leaking": "Power Pack Assembly",
    "Oil flow is very low": "Power Pack Assembly",
    "Hydraulic pump is not working": "Power Pack Assembly",
    "PLC is showing an error": "Electrical Design – PLC Programs",
    "HMI is not working": "Electrical Design – PLC Programs",
    "HMI display is blank": "Electrical Design – PLC Programs",
    "Machine is showing an alarm": "Electrical Design – PLC Programs",
    "Control panel is not working": "Control Panel Assembly",
    "Panel wiring problem": "Control Panel Assembly",
    "Fuse is getting damaged": "Control Panel Assembly",
    "Relay/contactor problem": "Control Panel Assembly",
    "Machine alignment problem": "Machine Assembly",
    "Machine assembly is loose": "Machine Assembly",
    "Machine component is damaged": "Machine Assembly",
    "Machine frame is damaged": "Fabrication",
    "Welding joint is broken": "Fabrication",
    "Shaft is damaged": "CNC Machining / Conventional",
    "Bush is damaged": "CNC Machining / Conventional",
    "Bore/diameter problem": "CNC Machining / Conventional",
    "Machined component is not fitting": "CNC Machining / Conventional",
    "Machine drawing has an error": "Mechanical Design",
    "Dimension is incorrect": "Mechanical Design",
    "Need modification in machine design": "Mechanical Design",
    "Need a replacement component": "Machine Assembly",
    "Machine installation problem": "Machine Assembly",
    "Machine is not giving proper output": "Machine Assembly"
}

def analyze_complaint(complaint_type: str, description: str, db: Session):
    """
    Analyzes the complaint to determine the appropriate department.
    Uses PREDEFINED_MAPPING if complaint_type is one of the 30 options.
    Otherwise uses AI/rule-based classification on the description.
    """
    if complaint_type in PREDEFINED_MAPPING:
        dept_name = PREDEFINED_MAPPING[complaint_type]
        if dept_name == "Admin Review / Unclassified":
            return {
                "primary_department_id": None,
                "secondary_department_ids": [],
                "confidence": "High",
                "reason": "Predefined complaint mapped to Admin Review"
            }
        
        # We need to find the department ID by name
        dept = db.query(Department).filter(Department.name.ilike(f"%{dept_name}%")).first()
        if dept:
            return {
                "primary_department_id": dept.id,
                "secondary_department_ids": [],
                "confidence": "High",
                "reason": f"Predefined complaint mapped to {dept.name}"
            }
            
    # Fallback to description analysis
    if not description:
        description = complaint_type
        
    return classify_complaint(description, db)

def classify_complaint(description: str, db: Session):
    """
    Rule-based complaint classification based on keywords in the DB.
    Returns: {
        "primary_department_id": int or None,
        "secondary_department_ids": list of ints,
        "confidence": "High", "Medium", or "Low",
        "reason": str
    }
    """
    desc_lower = description.lower()
    departments = db.query(Department).all()
    
    match_scores = {}
    for dept in departments:
        if not dept.keywords:
            continue
            
        score = 0
        matched_keywords = []
        kw_list = [k.strip().lower() for k in dept.keywords.split(',')]
        
        for kw in kw_list:
            if kw in desc_lower:
                score += 1
                matched_keywords.append(kw)
                
        if score > 0:
            match_scores[dept.id] = {
                "score": score,
                "name": dept.name,
                "matched": matched_keywords
            }
            
    if not match_scores:
        return {
            "primary_department_id": None,
            "secondary_department_ids": [],
            "confidence": "Low",
            "reason": "No relevant technical keywords matched in the complaint."
        }
        
    # Sort by score descending
    sorted_matches = sorted(match_scores.items(), key=lambda x: x[1]['score'], reverse=True)
    
    primary_id = sorted_matches[0][0]
    primary_info = sorted_matches[0][1]
    
    secondary_ids = []
    reason_parts = [f"Matched '{primary_info['name']}' based on: {', '.join(primary_info['matched'])}."]
    
    for dept_id, info in sorted_matches[1:]:
        secondary_ids.append(dept_id)
        reason_parts.append(f"Also matched '{info['name']}' based on: {', '.join(info['matched'])}.")
        
    confidence = "High" if primary_info['score'] > 1 else "Medium"
    
    return {
        "primary_department_id": primary_id,
        "secondary_department_ids": secondary_ids,
        "confidence": confidence,
        "reason": " ".join(reason_parts)
    }
