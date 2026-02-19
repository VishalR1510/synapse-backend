from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from database import get_db
from auth import get_current_user
from models import Industry, Match, Exchange, WasteUpload
from schemas import ExchangeRequest, ExchangeStatusUpdate, ExchangeResponse

router = APIRouter(prefix="/exchanges", tags=["Exchanges"])

VALID_TRANSITIONS = {
    "REQUESTED": "ACCEPTED",
    "ACCEPTED": "IN_TRANSIT",
    "IN_TRANSIT": "REUSED",
}


def _exchange_to_response(ex: Exchange, db: Session) -> dict:
    match = db.query(Match).filter(Match.id == ex.match_id).first()
    waste = db.query(WasteUpload).filter(WasteUpload.id == match.waste_id).first() if match else None
    producer = db.query(Industry).filter(Industry.id == match.producer_id).first() if match else None
    receiver = db.query(Industry).filter(Industry.id == match.receiver_id).first() if match else None

    return {
        "id": ex.id,
        "match_id": ex.match_id,
        "status": ex.status,
        "confirmed_at": ex.confirmed_at,
        "waste_type": waste.waste_type if waste else None,
        "producer_name": producer.name if producer else None,
        "receiver_name": receiver.name if receiver else None,
        "quantity_tons": waste.quantity_tons if waste else None,
        "net_benefit": match.net_benefit if match else None,
    }


@router.post("/request", response_model=ExchangeResponse)
def request_exchange(
    body: ExchangeRequest,
    db: Session = Depends(get_db),
    current_user: Industry = Depends(get_current_user),
):
    match = db.query(Match).filter(Match.id == body.match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    if match.feasibility_status != "FEASIBLE":
        raise HTTPException(status_code=400, detail="Match is not feasible")

    existing = db.query(Exchange).filter(Exchange.match_id == body.match_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Exchange already exists for this match")

    exchange = Exchange(match_id=body.match_id, status="REQUESTED")
    db.add(exchange)
    db.commit()
    db.refresh(exchange)

    return _exchange_to_response(exchange, db)


@router.patch("/{exchange_id}/status", response_model=ExchangeResponse)
def update_exchange_status(
    exchange_id: int,
    body: ExchangeStatusUpdate,
    db: Session = Depends(get_db),
    current_user: Industry = Depends(get_current_user),
):
    exchange = db.query(Exchange).filter(Exchange.id == exchange_id).first()
    if not exchange:
        raise HTTPException(status_code=404, detail="Exchange not found")

    # Validate transition
    expected_next = VALID_TRANSITIONS.get(exchange.status)
    if body.status != expected_next:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status transition from {exchange.status} to {body.status}",
        )

    exchange.status = body.status
    if body.status == "REUSED":
        exchange.confirmed_at = datetime.utcnow()
    db.commit()
    db.refresh(exchange)

    return _exchange_to_response(exchange, db)


@router.get("/my-exchanges", response_model=List[ExchangeResponse])
def get_my_exchanges(
    db: Session = Depends(get_db),
    current_user: Industry = Depends(get_current_user),
):
    # Get exchanges where user is producer or receiver
    matches = (
        db.query(Match)
        .filter(
            (Match.producer_id == current_user.id) | (Match.receiver_id == current_user.id)
        )
        .all()
    )
    match_ids = [m.id for m in matches]

    exchanges = (
        db.query(Exchange)
        .filter(Exchange.match_id.in_(match_ids))
        .order_by(Exchange.id.desc())
        .all()
    )

    return [_exchange_to_response(ex, db) for ex in exchanges]
