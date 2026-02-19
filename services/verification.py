"""
Verification Engine — 3 sequential checks.
Thresholds and algorithm details are internal and never exposed.
"""
import uuid
import json
from datetime import datetime
from sqlalchemy.orm import Session

from models import WasteUpload, WasteCertificate


def run_verification(waste: WasteUpload, db: Session) -> WasteUpload:
    """Run the 3-check verification pipeline on a waste upload."""

    # ── Check 1: Hazard Classification ────────────────
    if waste.hazard_classification.lower() != "non-hazardous":
        waste.verification_status = "REJECTED"
        waste.rejection_reason_code = "hazardous_classification"
        db.commit()
        db.refresh(waste)
        return waste

    # ── Check 2: Parameter Range Validation ───────────
    if waste.pH < 6.0 or waste.pH > 9.0:
        waste.verification_status = "REJECTED"
        waste.rejection_reason_code = "pH_out_of_range"
        db.commit()
        db.refresh(waste)
        return waste

    if waste.moisture_pct >= 60.0:
        waste.verification_status = "REJECTED"
        waste.rejection_reason_code = "moisture_too_high"
        db.commit()
        db.refresh(waste)
        return waste

    # ── Check 3: Lab Report Consistency (simulated) ───
    if not waste.lab_report_path:
        waste.verification_status = "REJECTED"
        waste.rejection_reason_code = "missing_lab_report"
        db.commit()
        db.refresh(waste)
        return waste

    if waste.pH < 5.5 or waste.pH > 10.0:
        waste.verification_status = "REJECTED"
        waste.rejection_reason_code = "lab_report_inconsistency"
        db.commit()
        db.refresh(waste)
        return waste

    # ── All checks passed ─────────────────────────────
    waste.verification_status = "VERIFIED"
    waste.rejection_reason_code = None
    db.commit()

    # Generate certificate
    cert = WasteCertificate(
        waste_id=waste.id,
        industry_id=waste.industry_id,
        trace_id=uuid.uuid4(),
        safety_verified=True,
        certificate_json=json.dumps({
            "waste_type": waste.waste_type,
            "quantity_tons": waste.quantity_tons,
            "verified_at": datetime.utcnow().isoformat(),
            "safety_verified": True,
        }),
        issued_at=datetime.utcnow(),
    )
    db.add(cert)
    db.commit()
    db.refresh(waste)
    return waste
