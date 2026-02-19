import os
import shutil
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List

from database import get_db
from auth import get_current_user
from models import Industry, WasteUpload, WasteCertificate
from schemas import WasteUploadResponse, WasteStatusResponse, CertificateResponse
from services.verification import run_verification
from services.rejection_messages import get_rejection_message

router = APIRouter(prefix="/waste", tags=["Waste"])

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


def _to_response(w: WasteUpload, db: Session) -> dict:
    """Convert WasteUpload to response dict with mapped rejection message."""
    data = {
        "id": w.id,
        "industry_id": w.industry_id,
        "waste_type": w.waste_type,
        "quantity_tons": w.quantity_tons,
        "moisture_pct": w.moisture_pct,
        "pH": w.pH,
        "hazard_classification": w.hazard_classification,
        "disposal_cost": w.disposal_cost,
        "lab_report_path": w.lab_report_path,
        "verification_status": w.verification_status,
        "rejection_message": (
            get_rejection_message(w.rejection_reason_code)
            if w.rejection_reason_code
            else None
        ),
        "created_at": w.created_at,
    }
    return data


@router.post("/upload", response_model=WasteUploadResponse)
async def upload_waste(
    waste_type: str = Form(...),
    quantity_tons: float = Form(...),
    moisture_pct: float = Form(...),
    pH: float = Form(...),
    hazard_classification: str = Form(...),
    disposal_cost: float = Form(...),
    lab_report: UploadFile = File(None),
    db: Session = Depends(get_db),
    current_user: Industry = Depends(get_current_user),
):
    # Save lab report if provided
    lab_report_path = None
    if lab_report and lab_report.filename:
        file_path = os.path.join(UPLOAD_DIR, f"{current_user.id}_{lab_report.filename}")
        with open(file_path, "wb") as f:
            shutil.copyfileobj(lab_report.file, f)
        lab_report_path = file_path

    waste = WasteUpload(
        industry_id=current_user.id,
        waste_type=waste_type,
        quantity_tons=quantity_tons,
        moisture_pct=moisture_pct,
        pH=pH,
        hazard_classification=hazard_classification,
        disposal_cost=disposal_cost,
        lab_report_path=lab_report_path,
        verification_status="PENDING",
    )
    db.add(waste)
    db.commit()
    db.refresh(waste)

    # Run verification automatically
    waste = run_verification(waste, db)

    return _to_response(waste, db)


@router.get("/my-uploads", response_model=List[WasteUploadResponse])
def get_my_uploads(
    db: Session = Depends(get_db),
    current_user: Industry = Depends(get_current_user),
):
    uploads = (
        db.query(WasteUpload)
        .filter(WasteUpload.industry_id == current_user.id)
        .order_by(WasteUpload.created_at.desc())
        .all()
    )
    return [_to_response(w, db) for w in uploads]


@router.get("/{waste_id}/status", response_model=WasteStatusResponse)
def get_waste_status(
    waste_id: int,
    db: Session = Depends(get_db),
    current_user: Industry = Depends(get_current_user),
):
    waste = db.query(WasteUpload).filter(WasteUpload.id == waste_id).first()
    if not waste:
        raise HTTPException(status_code=404, detail="Waste upload not found")

    cert = None
    if waste.verification_status == "VERIFIED":
        cert_obj = (
            db.query(WasteCertificate)
            .filter(WasteCertificate.waste_id == waste_id)
            .first()
        )
        if cert_obj:
            cert = CertificateResponse(
                id=cert_obj.id,
                waste_id=cert_obj.waste_id,
                trace_id=str(cert_obj.trace_id),
                safety_verified=cert_obj.safety_verified,
                issued_at=cert_obj.issued_at,
            )

    return WasteStatusResponse(
        id=waste.id,
        verification_status=waste.verification_status,
        rejection_message=(
            get_rejection_message(waste.rejection_reason_code)
            if waste.rejection_reason_code
            else None
        ),
        certificate=cert,
    )
