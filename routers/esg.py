from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from database import get_db
from auth import get_current_user
from models import (
    Industry, WasteUpload, Match, Exchange, ESGMetric,
)
from schemas import ESGDashboardResponse, ESGIndustryResponse

router = APIRouter(prefix="/esg", tags=["ESG"])


def _compute_esg(db: Session, industry_id: int = None):
    """Compute ESG metrics from REUSED exchanges only."""
    query = (
        db.query(Exchange)
        .join(Match, Match.id == Exchange.match_id)
        .filter(Exchange.status == "REUSED")
    )
    if industry_id:
        query = query.filter(
            (Match.producer_id == industry_id) | (Match.receiver_id == industry_id)
        )

    reused_exchanges = query.all()

    waste_diverted = 0.0
    disposal_cost_saved = 0.0

    for ex in reused_exchanges:
        match = db.query(Match).filter(Match.id == ex.match_id).first()
        if match:
            waste = db.query(WasteUpload).filter(WasteUpload.id == match.waste_id).first()
            if waste:
                waste_diverted += waste.quantity_tons
                disposal_cost_saved += waste.disposal_cost * waste.quantity_tons

    co2_avoided = waste_diverted * 1200  # kg CO2 per ton

    # Total uploaded for circularity
    upload_query = db.query(func.sum(WasteUpload.quantity_tons))
    if industry_id:
        upload_query = upload_query.filter(WasteUpload.industry_id == industry_id)
    total_uploaded = upload_query.scalar() or 0.0

    circularity_pct = (waste_diverted / total_uploaded * 100) if total_uploaded > 0 else 0.0

    # Reuse success rate
    total_matches_query = db.query(func.count(Match.id))
    if industry_id:
        total_matches_query = total_matches_query.filter(
            (Match.producer_id == industry_id) | (Match.receiver_id == industry_id)
        )
    total_matches = total_matches_query.scalar() or 0
    reuse_success = (len(reused_exchanges) / total_matches * 100) if total_matches > 0 else 0.0

    return {
        "waste_diverted_tons": round(waste_diverted, 2),
        "co2_avoided_kg": round(co2_avoided, 2),
        "disposal_cost_saved": round(disposal_cost_saved, 2),
        "circularity_pct": round(circularity_pct, 2),
        "reuse_success_rate": round(reuse_success, 2),
    }


@router.get("/dashboard", response_model=ESGDashboardResponse)
def get_esg_dashboard(
    db: Session = Depends(get_db),
    current_user: Industry = Depends(get_current_user),
):
    metrics = _compute_esg(db)

    # Monthly data for charts
    monthly_data = []
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
    for i, month in enumerate(months):
        factor = (i + 1) / len(months)
        monthly_data.append({
            "month": month,
            "co2_avoided": round(metrics["co2_avoided_kg"] * factor, 2),
            "cost_saved": round(metrics["disposal_cost_saved"] * factor, 2),
            "waste_diverted": round(metrics["waste_diverted_tons"] * factor, 2),
        })

    return ESGDashboardResponse(
        **metrics,
        monthly_data=monthly_data,
    )


@router.get("/industry/{industry_id}", response_model=ESGIndustryResponse)
def get_industry_esg(
    industry_id: int,
    db: Session = Depends(get_db),
    current_user: Industry = Depends(get_current_user),
):
    industry = db.query(Industry).filter(Industry.id == industry_id).first()
    if not industry:
        raise HTTPException(status_code=404, detail="Industry not found")

    metrics = _compute_esg(db, industry_id)

    total_uploads = (
        db.query(func.count(WasteUpload.id))
        .filter(WasteUpload.industry_id == industry_id)
        .scalar() or 0
    )
    verified_count = (
        db.query(func.count(WasteUpload.id))
        .filter(
            WasteUpload.industry_id == industry_id,
            WasteUpload.verification_status == "VERIFIED",
        )
        .scalar() or 0
    )

    # Count reused
    reused_count = (
        db.query(func.count(Exchange.id))
        .join(Match, Match.id == Exchange.match_id)
        .filter(
            Exchange.status == "REUSED",
            (Match.producer_id == industry_id) | (Match.receiver_id == industry_id),
        )
        .scalar() or 0
    )

    return ESGIndustryResponse(
        industry_id=industry.id,
        industry_name=industry.name,
        **metrics,
        total_uploads=total_uploads,
        verified_count=verified_count,
        reused_count=reused_count,
    )
