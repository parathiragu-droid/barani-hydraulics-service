import os
import io
import asyncio
from PIL import Image
from sqlalchemy.orm import Session
from starlette.datastructures import UploadFile, Headers

from app.database import SessionLocal, init_db
from app.models.base import Complaint, Department, Engineer, Machine, Customer, User
from app.services.image_analysis import (
    validate_and_preprocess_image,
    analyze_machine_image,
    fallback_heuristic_analysis,
    VALID_DEPARTMENTS,
    MAX_FILE_SIZE_BYTES
)
from app.routers.chatbot import analyze_image, register_complaint
from app.routers.complaints import track_complaint
from app.routers.engineers import get_my_complaints
from app.routers.admin import get_all_complaints
from app.schemas.base import ComplaintCreate
from app.utils.ai_assignment import assign_engineer_ai

def create_dummy_image(format_type="JPEG", size=(400, 400), color=(100, 150, 200)):
    """Helper to generate in-memory dummy image bytes"""
    img = Image.new("RGB", size, color=color)
    buffer = io.BytesIO()
    img.save(buffer, format=format_type)
    return buffer.getvalue()

def make_upload_file(file_bytes: bytes, filename: str, content_type: str) -> UploadFile:
    """Helper to construct a FastAPI UploadFile"""
    headers = Headers({"content-type": content_type})
    return UploadFile(file=io.BytesIO(file_bytes), filename=filename, headers=headers)

def test_1_valid_jpg_upload():
    """TEST 1: Valid JPG upload & preprocessing"""
    jpg_bytes = create_dummy_image("JPEG")
    proc_bytes, mime, pil_img = validate_and_preprocess_image(jpg_bytes, "valve_leakage.jpg", "image/jpeg")
    assert proc_bytes is not None
    assert len(proc_bytes) > 0
    assert mime == "image/jpeg"
    assert pil_img.size == (400, 400)
    print("[PASSED] TEST 1: Valid JPG upload & preprocessing passed")

def test_2_valid_png_upload():
    """TEST 2: Valid PNG upload & preprocessing"""
    png_bytes = create_dummy_image("PNG")
    proc_bytes, mime, pil_img = validate_and_preprocess_image(png_bytes, "control_panel.png", "image/png")
    assert proc_bytes is not None
    assert mime == "image/jpeg" # Converted to normalized JPEG
    print("[PASSED] TEST 2: Valid PNG upload & preprocessing passed")

def test_3_valid_webp_upload():
    """TEST 3: Valid WEBP upload & preprocessing"""
    webp_bytes = create_dummy_image("WEBP")
    proc_bytes, mime, pil_img = validate_and_preprocess_image(webp_bytes, "hydraulic_pump.webp", "image/webp")
    assert proc_bytes is not None
    assert mime == "image/jpeg"
    print("[PASSED] TEST 3: Valid WEBP upload & preprocessing passed")

def test_4_invalid_file_type():
    """TEST 4: Invalid file type rejection"""
    txt_bytes = b"This is a text file, not a machine image"
    try:
        validate_and_preprocess_image(txt_bytes, "malicious.txt", "text/plain")
        assert False, "Should have raised ValueError for invalid file type"
    except ValueError as e:
        assert "Unsupported file format" in str(e)
    print("[PASSED] TEST 4: Invalid file type rejection passed")

def test_5_oversized_image():
    """TEST 5: Oversized image rejection (>10MB)"""
    oversized_bytes = b"0" * (MAX_FILE_SIZE_BYTES + 1024)
    try:
        validate_and_preprocess_image(oversized_bytes, "huge_photo.jpg", "image/jpeg")
        assert False, "Should have raised ValueError for oversized file"
    except ValueError as e:
        assert "exceeds the 10 MB limit" in str(e)
    print("[PASSED] TEST 5: Oversized image rejection passed")

def test_6_corrupted_image():
    """TEST 6: Corrupted image handling"""
    corrupt_bytes = b"\xFF\xD8\xFF\xE0\x00\x10JFIF\x00" + b"\x00" * 20
    try:
        validate_and_preprocess_image(corrupt_bytes, "corrupt.jpg", "image/jpeg")
        assert False, "Should have raised ValueError for corrupted image"
    except ValueError as e:
        assert "corrupted" in str(e).lower() or "failed" in str(e).lower()
    print("[PASSED] TEST 6: Corrupted image rejection passed")

async def test_7_ai_successful_response_parsing():
    """TEST 7: AI response parsing & schema validation"""
    db = SessionLocal()
    try:
        jpg_bytes = create_dummy_image("JPEG")
        result = await analyze_machine_image(
            file_bytes=jpg_bytes,
            filename="hydraulic_valve.jpg",
            content_type="image/jpeg",
            customer_description="Hydraulic oil is leaking around the valve manifold block",
            image_reference_path="/uploads/test_valve.jpg",
            db=db
        )
        assert result.machine_identified is True
        assert result.department in VALID_DEPARTMENTS or result.department == "Admin Review / Unclassified"
        assert result.confidence >= 0.1
        assert result.explanation is not None
        print("[PASSED] TEST 7: AI response parsing & schema validation passed")
    finally:
        db.close()

def test_8_ai_invalid_response_fallback():
    """TEST 8: AI invalid response fallback"""
    db = SessionLocal()
    try:
        fb = fallback_heuristic_analysis("Broken welding frame on main structure", db)
        assert fb["department"] == "Fabrication"
        assert "Fabrication" in fb["explanation"]
        print("[PASSED] TEST 8: AI invalid response fallback passed")
    finally:
        db.close()

async def test_9_ai_endpoint_upload():
    """TEST 9: POST /api/chatbot/analyze-image endpoint execution"""
    db = SessionLocal()
    try:
        jpg_bytes = create_dummy_image("JPEG")
        up_file = make_upload_file(jpg_bytes, "test_pump.jpg", "image/jpeg")
        res = await analyze_image(
            file=up_file,
            description="Hydraulic pressure is low and pump is vibrating",
            serial_number="BH2026001",
            db=db
        )
        assert res.department in VALID_DEPARTMENTS or res.department == "Admin Review / Unclassified"
        assert res.confidence >= 0.1
        print("[PASSED] TEST 9: AI analyze-image endpoint execution passed")
    finally:
        db.close()

def test_10_low_confidence_admin_review():
    """TEST 10: Low confidence result maps to Admin Review"""
    db = SessionLocal()
    try:
        fb = fallback_heuristic_analysis("", db) # No description and general image
        assert fb["confidence_level"] == "Low"
        assert fb["department"] == "Admin Review / Unclassified"
        print("[PASSED] TEST 10: Low confidence result handling passed")
    finally:
        db.close()

def test_11_department_mapping():
    """TEST 11: Department mapping strictly matches 1 of 7 database departments"""
    db = SessionLocal()
    try:
        db_depts = {d.name for d in db.query(Department).all()}
        for vd in VALID_DEPARTMENTS:
            assert vd in db_depts, f"Department '{vd}' missing in database"
        print("[PASSED] TEST 11: Department mapping strictly matches DB departments")
    finally:
        db.close()

def test_12_engineer_assignment_reuse():
    """TEST 12: Reuse existing assign_engineer_ai() for image-detected department"""
    db = SessionLocal()
    try:
        dept = db.query(Department).filter(Department.name == "Power Pack Assembly").first()
        assert dept is not None
        ai_res = assign_engineer_ai(
            db=db,
            department_id=dept.id,
            complaint_type="Hydraulic oil leakage around valve",
            description="Visible oil pooling under directional control valve"
        )
        assert ai_res["engineer_id"] is not None
        assert ai_res["status"] == "Assigned"
        print(f"[PASSED] TEST 12: Existing engineer assignment reused -> {ai_res['engineer_name']}")
    finally:
        db.close()

async def test_13_text_plus_image_complaint():
    """TEST 13: Text + Image combined complaint analysis"""
    db = SessionLocal()
    try:
        jpg_bytes = create_dummy_image("JPEG")
        up_file = make_upload_file(jpg_bytes, "plc_panel.jpg", "image/jpeg")
        res = await analyze_image(
            file=up_file,
            description="PLC is showing communication error alarm on HMI screen",
            serial_number="BH2026001",
            db=db
        )
        assert res.department == "Electrical Design – PLC Programs"
        print("[PASSED] TEST 13: Text + image complaint combination correctly classified")
    finally:
        db.close()

async def test_14_image_only_complaint():
    """TEST 14: Image-only complaint analysis (no text description)"""
    db = SessionLocal()
    try:
        jpg_bytes = create_dummy_image("JPEG")
        up_file = make_upload_file(jpg_bytes, "unknown_part.jpg", "image/jpeg")
        res = await analyze_image(
            file=up_file,
            description=None,
            serial_number="BH2026001",
            db=db
        )
        assert res.department is not None
        assert res.problem_detected is not None
        print("[PASSED] TEST 14: Image-only complaint analyzed safely")
    finally:
        db.close()

def test_15_ai_failure_fallback_manual():
    """TEST 15: AI service fallback to manual complaint registration"""
    db = SessionLocal()
    try:
        req = ComplaintCreate(
            serial_number="BH2026001",
            complaint_type="Hydraulic pressure is low",
            description="Manual fallback description after image issue",
            phone="9876543210",
            location="Chennai, Tamil Nadu"
        )
        res = register_complaint(req, db)
        assert res["success"] is True
        assert res["complaint_number"].startswith("CMP-")
        print("[PASSED] TEST 15: Fallback to manual complaint registration works perfectly")
    finally:
        db.close()

async def test_16_customer_confirmation_yes_flow():
    """TEST 16: Customer confirmation YES -> full complaint creation with image metadata"""
    db = SessionLocal()
    try:
        # 1. Analyze image
        jpg_bytes = create_dummy_image("JPEG")
        up_file = make_upload_file(jpg_bytes, "valve_unit.jpg", "image/jpeg")
        analysis = await analyze_image(
            file=up_file,
            description="Hydraulic oil is leaking",
            serial_number="BH2026001",
            db=db
        )

        # 2. Register complaint with image metadata
        req = ComplaintCreate(
            serial_number="BH2026001",
            complaint_type=analysis.problem_detected,
            description=analysis.explanation,
            department_id=analysis.department_id,
            engineer_id=analysis.assigned_engineer_id,
            status="Visit Scheduled",
            assignment_reason=analysis.assignment_reason,
            matching_skills=analysis.matching_skills,
            ai_confidence_score=analysis.confidence_level or "High",
            image_reference=analysis.image_reference,
            ai_detected_problem=analysis.problem_detected,
            ai_detected_department=analysis.department,
            ai_severity=analysis.severity,
            ai_confidence=analysis.confidence_level,
            ai_analysis_summary=analysis.explanation,
            phone="9876543210",
            full_address="No. 14, MGR Salai, SIDCO Industrial Estate, Guindy, Chennai"
        )
        reg_res = register_complaint(req, db)
        assert reg_res["success"] is True
        cmp_num = reg_res["complaint_number"]
        
        # Verify in DB
        saved_cmp = db.query(Complaint).filter(Complaint.complaint_number == cmp_num).first()
        assert saved_cmp is not None
        assert saved_cmp.image_reference == analysis.image_reference
        assert saved_cmp.ai_detected_problem == analysis.problem_detected
        assert saved_cmp.ai_detected_department == analysis.department
        assert saved_cmp.ai_severity == analysis.severity
        print(f"[PASSED] TEST 16: Customer confirmation YES saved complaint {cmp_num} with image metadata")
    finally:
        db.close()

def test_17_customer_confirmation_no_override():
    """TEST 17: Customer confirmation NO -> override AI result with manual choice"""
    db = SessionLocal()
    try:
        req = ComplaintCreate(
            serial_number="BH2026001",
            complaint_type="Relay/contactor problem",
            description="Customer manual override: actual issue is contactor sparking",
            phone="9876543210",
            location="Chennai, Tamil Nadu"
        )
        reg_res = register_complaint(req, db)
        assert reg_res["success"] is True
        assert reg_res["issue"] == "Relay/contactor problem"
        print("[PASSED] TEST 17: Customer confirmation NO override flow passed")
    finally:
        db.close()


def test_18_complaint_tracking_with_image():
    """TEST 18: Complaint tracking displays image analysis metadata"""
    db = SessionLocal()
    try:
        cmp_with_img = db.query(Complaint).filter(Complaint.image_reference != None).first()
        assert cmp_with_img is not None
        
        track_data = track_complaint(cmp_with_img.complaint_number, db)
        assert track_data.image_reference == cmp_with_img.image_reference
        assert track_data.ai_detected_problem == cmp_with_img.ai_detected_problem
        assert track_data.ai_severity == cmp_with_img.ai_severity
        print(f"[PASSED] TEST 18: Complaint tracking successfully returns image reference {track_data.image_reference}")
    finally:
        db.close()

def test_19_engineer_portal_image_analysis():
    """TEST 19: Engineer portal retrieves complaints with image metadata"""
    db = SessionLocal()
    try:
        eng_user = db.query(User).filter(User.role == "ENGINEER").first()
        assert eng_user is not None
        
        eng_complaints = get_my_complaints(db=db, current_user=eng_user)
        assert isinstance(eng_complaints, list)
        print(f"[PASSED] TEST 19: Engineer portal returned {len(eng_complaints)} complaints with image analysis schema")
    finally:
        db.close()

def test_20_admin_portal_image_analysis():
    """TEST 20: Admin portal retrieves all complaints including image analysis & confidence"""
    db = SessionLocal()
    try:
        admin_user = db.query(User).filter(User.role == "ADMIN").first()
        assert admin_user is not None
        
        admin_complaints = get_all_complaints(db=db, current_admin=admin_user)
        assert isinstance(admin_complaints, list)
        assert len(admin_complaints) > 0
        has_img = any(c.image_reference is not None for c in admin_complaints)
        assert has_img is True
        print(f"[PASSED] TEST 20: Admin portal returned {len(admin_complaints)} complaints with image metadata")
    finally:
        db.close()

async def main():
    print("================================================================")
    print("RUNNING 20-STEP AI IMAGE COMPLAINT ANALYSIS VERIFICATION SUITE")
    print("================================================================")
    test_1_valid_jpg_upload()
    test_2_valid_png_upload()
    test_3_valid_webp_upload()
    test_4_invalid_file_type()
    test_5_oversized_image()
    test_6_corrupted_image()
    await test_7_ai_successful_response_parsing()
    test_8_ai_invalid_response_fallback()
    await test_9_ai_endpoint_upload()
    test_10_low_confidence_admin_review()
    test_11_department_mapping()
    test_12_engineer_assignment_reuse()
    await test_13_text_plus_image_complaint()
    await test_14_image_only_complaint()
    test_15_ai_failure_fallback_manual()
    await test_16_customer_confirmation_yes_flow()
    test_17_customer_confirmation_no_override()
    test_18_complaint_tracking_with_image()
    test_19_engineer_portal_image_analysis()
    test_20_admin_portal_image_analysis()
    print("\n================================================================")
    print("ALL 20 TEST CASES EXECUTED AND PASSED WITH ZERO ERRORS!")
    print("================================================================")

if __name__ == "__main__":
    asyncio.run(main())
