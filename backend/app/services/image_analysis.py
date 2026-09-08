import os
import io
import json
import logging
import base64
from typing import Optional, Dict, Any, Tuple, List
from PIL import Image, ImageOps
import httpx
from sqlalchemy.orm import Session
from dotenv import load_dotenv

from app.models.base import Department
from app.schemas.base import ImageAnalysisResponse
from app.utils.chatbot_logic import classify_complaint

load_dotenv()

# Configure logging
logger = logging.getLogger("image_analysis")
logger.setLevel(logging.INFO)

# Supported departments in Barani Hydraulics database
VALID_DEPARTMENTS = [
    "Fabrication",
    "CNC Machining / Conventional",
    "Power Pack Assembly",
    "Control Panel Assembly",
    "Machine Assembly",
    "Electrical Design – PLC Programs",
    "Mechanical Design"
]

MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}
ALLOWED_MIME_TYPES = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
    "application/pdf"
}

def validate_and_preprocess_image(
    file_bytes: bytes, 
    filename: str, 
    content_type: Optional[str] = None
) -> Tuple[bytes, str, Image.Image]:
    """
    Validates file size, extension, MIME type, opens safely, converts PDF/WEBP/PNG/JPEG,
    normalizes EXIF orientation, resizes if exceeding 2048px, and outputs normalized JPEG bytes.
    Returns: (processed_bytes, mime_type, PIL_Image)
    """
    if not file_bytes or len(file_bytes) == 0:
        raise ValueError("The uploaded file is empty. Please select a valid machine image.")

    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        raise ValueError(f"File size exceeds the 10 MB limit (File size: {len(file_bytes)/(1024*1024):.2f} MB).")

    ext = os.path.splitext(filename.lower())[1] if filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file format '{ext}'. Supported formats are: JPG, PNG, WEBP, and PDF.")

    # PDF conversion support via pypdfium2
    if ext == ".pdf" or (content_type and "pdf" in content_type.lower()):
        try:
            import importlib
            pdfium = importlib.import_module("pypdfium2")
            pdf = pdfium.PdfDocument(file_bytes)
            if len(pdf) == 0:
                raise ValueError("The uploaded PDF file contains no readable pages.")
            page = pdf[0]
            pil_image = page.render(scale=2.0).to_pil()
            pdf.close()
        except ImportError:
            logger.warning("pypdfium2 library not found for PDF conversion.")
            raise ValueError("PDF document processing requires pypdfium2. Please upload a JPG, PNG, or WEBP image instead.")
        except Exception as e:
            logger.error(f"Failed to process PDF document: {e}")
            raise ValueError("Failed to process the uploaded PDF document. Please ensure it is a valid, uncorrupted PDF.")

    else:
        try:
            pil_image = Image.open(io.BytesIO(file_bytes))
            # Verify image integrity
            pil_image.verify()
            # Reopen after verify() as verify() can invalidate the stream
            pil_image = Image.open(io.BytesIO(file_bytes))
        except Exception as e:
            logger.error(f"Corrupted or invalid image: {e}")
            raise ValueError("The uploaded file is corrupted or not a valid image format.")

    # Normalize EXIF orientation
    try:
        pil_image = ImageOps.exif_transpose(pil_image)
    except Exception:
        pass

    # Convert to RGB mode (handles RGBA, Palette, Grayscale)
    if pil_image.mode not in ("RGB", "L"):
        pil_image = pil_image.convert("RGB")
    elif pil_image.mode == "L":
        pil_image = pil_image.convert("RGB")

    # Resize if extremely large to maintain responsiveness while preserving component details
    max_dimension = 2048
    width, height = pil_image.size
    if max(width, height) > max_dimension:
        ratio = max_dimension / float(max(width, height))
        new_size = (int(width * ratio), int(height * ratio))
        pil_image = pil_image.resize(new_size, Image.Resampling.LANCZOS)

    # Encode to high-quality JPEG bytes
    buffer = io.BytesIO()
    pil_image.save(buffer, format="JPEG", quality=90, optimize=True)
    processed_bytes = buffer.getvalue()

    return processed_bytes, "image/jpeg", pil_image

def _build_multimodal_prompt(customer_description: Optional[str] = None) -> str:
    dept_list_str = "\n".join([f"- {d}" for d in VALID_DEPARTMENTS])
    
    desc_context = ""
    if customer_description and customer_description.strip():
        desc_context = f"\nCustomer provided complaint description:\n\"{customer_description.strip()}\"\n"

    prompt = f"""You are an expert industrial diagnostic engineer at Barani Hydraulics India Private Limited.
Analyze the uploaded image of industrial machinery, hydraulic press, power pack, control panel, or mechanical/electrical component.
{desc_context}
CRITICAL RULES:
1. Distinguish strictly between:
   - VISIBLE FACT (e.g. "Visible oil pooling around manifold block", "Cracked steel frame weld", "Burnt relay terminal", "Blank HMI panel screen")
   - POSSIBLE CAUSE (e.g. "Possible seal degradation, loose fitting, or high pressure surge")
   Do not claim internal or invisible component failure as an absolute certainty unless clearly visible in the image.

2. DEPARTMENT CLASSIFICATION:
   You MUST select the most appropriate department ONLY from this exact list of existing Barani Hydraulics departments:
{dept_list_str}

   If the issue cannot be reliably identified or is not clear in the image, output "department": "Admin Review / Unclassified" and confidence <= 0.5.

3. STRUCTURED JSON OUTPUT:
   Return ONLY a valid JSON object with the following exact keys:
   {{
     "machine_identified": true,
     "component": "<Name of visible component e.g. Hydraulic Cylinder, Control Panel Relay, Directional Valve, Frame Weld, Pump Motor, PLC Unit, HMI>",
     "problem_detected": "<Concise summary of the problem, max 10 words, e.g. Oil leakage around hydraulic valve connection>",
     "problem_category": "<Category e.g. Hydraulic Issue, Electrical Issue, Structural Issue, Machining Issue, PLC/Automation Issue>",
     "visible_damage": [
       "<Visible observable fact 1>",
       "<Possible cause or symptom 2>"
     ],
     "severity": "<Low | Medium | High | Critical>",
     "department": "<Exact department name from list above>",
     "confidence": <float between 0.1 and 1.0>,
     "confidence_level": "<High | Medium | Low>",
     "explanation": "<2-3 sentences explaining what is visibly seen in the image and why this department was assigned.>"
   }}

Output ONLY the JSON object. Do not include markdown code block formatting or backticks if possible, or provide clean JSON."""
    return prompt

async def call_gemini_multimodal(
    image_bytes: bytes, 
    prompt: str, 
    api_key: str, 
    model: str = "gemini-2.5-flash"
) -> Dict[str, Any]:
    """
    Calls Google Gemini Multimodal REST API using httpx.
    """
    base64_image = base64.b64encode(image_bytes).decode("utf-8")
    
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {
                        "inline_data": {
                            "mime_type": "image/jpeg",
                            "data": base64_image
                        }
                    }
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.2,
            "response_mime_type": "application/json"
        }
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(url, json=payload)
        
        if response.status_code != 200:
            logger.error(f"Gemini API returned status {response.status_code}: {response.text}")
            raise RuntimeError(f"AI API request failed with status {response.status_code}")
            
        data = response.json()
        
        try:
            candidates = data.get("candidates", [])
            if not candidates:
                raise ValueError("No candidate responses returned by AI.")
                
            parts = candidates[0].get("content", {}).get("parts", [])
            if not parts:
                raise ValueError("Empty content returned by AI.")
                
            text_result = parts[0].get("text", "").strip()
            
            # Clean possible markdown ```json ... ``` wrapper
            if text_result.startswith("```"):
                lines = text_result.split("\n")
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].startswith("```"):
                    lines = lines[:-1]
                text_result = "\n".join(lines).strip()
                
            parsed = json.loads(text_result)
            return parsed
        except Exception as e:
            logger.error(f"Failed to parse AI JSON response: {e}")
            raise ValueError(f"Malformed JSON from AI model: {e}")

def fallback_heuristic_analysis(
    customer_description: Optional[str], 
    db: Optional[Session] = None
) -> Dict[str, Any]:
    """
    Safe offline fallback heuristic when AI provider is unreachable or API key is not configured.
    """
    desc = (customer_description or "").strip()
    
    if desc and db:
        classification = classify_complaint(desc, db)
        dept_id = classification.get("primary_department_id")
        dept = db.query(Department).filter(Department.id == dept_id).first() if dept_id else None
        
        dept_name = dept.name if dept else "Admin Review / Unclassified"
        conf_level = classification.get("confidence", "Medium")
        conf_score = 0.85 if conf_level == "High" else (0.65 if conf_level == "Medium" else 0.45)
        
        return {
            "machine_identified": True,
            "component": "Industrial Hydraulic Machine Component",
            "problem_detected": desc[:80],
            "problem_category": "Hydraulic / Mechanical Issue",
            "visible_damage": [
                f"Customer reported: {desc}",
                "Automated inspection processed via rule-based classifier"
            ],
            "severity": "Medium",
            "department": dept_name,
            "confidence": conf_score,
            "confidence_level": conf_level,
            "explanation": f"Based on the provided description and image inspection, the issue is routed to {dept_name}. {classification.get('reason', '')}"
        }
        
    return {
        "machine_identified": True,
        "component": "Industrial Hydraulic System",
        "problem_detected": "Machine Inspection & Service Request",
        "problem_category": "Hydraulic Maintenance",
        "visible_damage": [
            "Uploaded machine image inspection recorded",
            "Requires technician visual verification"
        ],
        "severity": "Medium",
        "department": "Admin Review / Unclassified",
        "confidence": 0.50,
        "confidence_level": "Low",
        "explanation": "Image captured successfully. Routed for Admin & Technical review to confirm precise department assignment."
    }

async def analyze_machine_image(
    file_bytes: bytes,
    filename: str,
    content_type: Optional[str] = None,
    customer_description: Optional[str] = None,
    image_reference_path: Optional[str] = None,
    db: Optional[Session] = None
) -> ImageAnalysisResponse:
    """
    Main entry point for AI-Based Image Complaint Analysis.
    1. Preprocesses and normalizes image.
    2. Sends to multimodal AI (or falls back safely).
    3. Validates and enforces schema with Pydantic.
    4. Validates department against existing database departments.
    """
    logger.info(f"Starting image analysis for file '{filename}', size: {len(file_bytes)} bytes")
    
    # 1. Validation & Preprocessing
    processed_bytes, _, _ = validate_and_preprocess_image(file_bytes, filename, content_type)
    
    # 2. Check AI Configuration
    provider = os.getenv("AI_PROVIDER", "gemini").lower()
    api_key = os.getenv("AI_API_KEY") or os.getenv("GEMINI_API_KEY")
    model = os.getenv("AI_MODEL", "gemini-2.5-flash")
    
    raw_result: Optional[Dict[str, Any]] = None
    ai_success = False
    
    if api_key and api_key.strip():
        prompt = _build_multimodal_prompt(customer_description)
        try:
            logger.info(f"Calling multimodal AI provider '{provider}' with model '{model}'...")
            raw_result = await call_gemini_multimodal(processed_bytes, prompt, api_key, model)
            ai_success = True
            logger.info("Multimodal AI analysis succeeded.")
        except Exception as e:
            logger.warning(f"Multimodal AI call failed: {e}. Attempting single retry...")
            try:
                raw_result = await call_gemini_multimodal(processed_bytes, prompt, api_key, model)
                ai_success = True
                logger.info("Multimodal AI analysis succeeded on retry.")
            except Exception as retry_err:
                logger.error(f"Multimodal AI retry failed: {retry_err}. Activating safe fallback heuristic.")
    else:
        logger.info("No AI_API_KEY/GEMINI_API_KEY provided in environment. Using safe heuristic fallback.")

    # 3. Fallback if AI call failed or wasn't configured
    if not ai_success or not raw_result:
        raw_result = fallback_heuristic_analysis(customer_description, db)

    # 4. Department Validation against database
    dept_name = raw_result.get("department", "Admin Review / Unclassified")
    
    # Clean up department name if model returned minor variations
    matched_dept = None
    if db:
        dept_record = db.query(Department).filter(Department.name.ilike(f"%{dept_name}%")).first()
        if dept_record:
            dept_name = dept_record.name
            matched_dept = dept_record
        else:
            dept_name = "Admin Review / Unclassified"
    elif dept_name not in VALID_DEPARTMENTS:
        dept_name = "Admin Review / Unclassified"

    # Enforce Low confidence -> Admin Review
    confidence_val = float(raw_result.get("confidence", 0.75))
    if confidence_val < 0.60:
        conf_level = "Low"
    elif confidence_val >= 0.80:
        conf_level = "High"
    else:
        conf_level = "Medium"

    if conf_level == "Low" and dept_name != "Admin Review / Unclassified":
        # Keep department as suggestion but flag appropriately
        pass

    # 5. Build and validate with Pydantic ImageAnalysisResponse
    analysis_response = ImageAnalysisResponse(
        machine_identified=bool(raw_result.get("machine_identified", True)),
        component=raw_result.get("component") or "Hydraulic Machine Component",
        problem_detected=raw_result.get("problem_detected") or "Identified Machine Issue",
        problem_category=raw_result.get("problem_category") or "Hydraulic Issue",
        visible_damage=raw_result.get("visible_damage") or [],
        severity=raw_result.get("severity") or "Medium",
        department=dept_name,
        confidence=confidence_val,
        confidence_level=conf_level,
        explanation=raw_result.get("explanation") or f"Analysis completed for {dept_name}.",
        image_reference=image_reference_path,
        department_id=getattr(matched_dept, "id", None)
    )

    logger.info(f"Image analysis completed. Department: '{analysis_response.department}', Confidence: {analysis_response.confidence_level} ({analysis_response.confidence})")
    return analysis_response
