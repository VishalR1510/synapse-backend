from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from database import get_db
from auth import get_current_user
from models import Industry, WasteUpload, Match
from schemas import MatchResponse
from services.matching import find_matches, get_priority_tier, DISTANCE_LIMITS

router = APIRouter(prefix="/matches", tags=["Matches"])


def _match_to_response(match: Match, priority: str, db: Session) -> dict:
    receiver = db.query(Industry).filter(Industry.id == match.receiver_id).first()
    return {
        "id": match.id,
        "waste_id": match.waste_id,
        "producer_id": match.producer_id,
        "receiver_id": match.receiver_id,
        "receiver_name": receiver.name if receiver else None,
        "receiver_city": receiver.city if receiver else None,
        "receiver_type": receiver.type if receiver else None,
        "distance_km": match.distance_km,
        "transport_cost": match.transport_cost,
        "reuse_benefit": match.reuse_benefit,
        "net_benefit": match.net_benefit,
        "feasibility_status": match.feasibility_status,
        "priority_tier": priority,
    }


@router.post("/run/{waste_id}", response_model=List[MatchResponse])
def run_matching(
    waste_id: int,
    db: Session = Depends(get_db),
    current_user: Industry = Depends(get_current_user),
):
    waste = db.query(WasteUpload).filter(WasteUpload.id == waste_id).first()
    if not waste:
        raise HTTPException(status_code=404, detail="Waste upload not found")
    if waste.industry_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    if waste.verification_status != "VERIFIED":
        raise HTTPException(status_code=400, detail="Waste must be verified before matching")

    # Remove old matches for this waste
    db.query(Match).filter(Match.waste_id == waste_id).delete()
    db.commit()

    results = find_matches(waste, db)
    return [_match_to_response(m, p, db) for m, p in results]


@router.get("/{waste_id}", response_model=List[MatchResponse])
def get_matches(
    waste_id: int,
    db: Session = Depends(get_db),
    current_user: Industry = Depends(get_current_user),
):
    matches = (
        db.query(Match)
        .filter(Match.waste_id == waste_id)
        .order_by(Match.net_benefit.desc())
        .all()
    )

    results = []
    for m in matches:
        waste = db.query(WasteUpload).filter(WasteUpload.id == m.waste_id).first()
        max_dist = DISTANCE_LIMITS.get(waste.waste_type, 100) if waste else 100
        priority = get_priority_tier(m.distance_km, max_dist)
        results.append(_match_to_response(m, priority, db))

    return results
