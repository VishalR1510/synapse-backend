"""
Matching Engine — pure rule-based, no AI.
Uses compatibility map, distance limits, Haversine, and economic feasibility.
"""
import math
from typing import List
from sqlalchemy.orm import Session

from models import WasteUpload, Industry, Match
from services.economics import calculate_net_benefit


# ── Compatibility Map ─────────────────────────────────
COMPATIBILITY = {
    "textile_sludge": ["brick_cement"],
    "cotton_waste": ["paper"],
    "paper_sludge": ["brick_cement"],
    "fly_ash": ["brick_cement", "construction"],
}

# ── Distance Limits (km) ─────────────────────────────
DISTANCE_LIMITS = {
    "fly_ash": 150,
    "paper_sludge": 80,
    "textile_sludge": 100,
    "cotton_waste": 200,
}


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance in km between two lat/lng points."""
    R = 6371  # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(R * c, 2)


def get_priority_tier(distance_km: float, max_distance: float) -> str:
    """Determine priority tier based on distance."""
    if distance_km < 50:
        return "HIGH"
    elif distance_km <= max_distance:
        return "CONDITIONAL"
    else:
        return "REJECTED"


def find_matches(waste: WasteUpload, db: Session) -> List[Match]:
    """
    Find compatible receivers for a verified waste upload.
    Gate conditions:
    1. Waste must be VERIFIED
    2. Compatible receiver within distance limit
    3. Net benefit > 0
    """
    if waste.verification_status != "VERIFIED":
        return []

    compatible_types = COMPATIBILITY.get(waste.waste_type, [])
    if not compatible_types:
        return []

    max_distance = DISTANCE_LIMITS.get(waste.waste_type, 100)

    # Get producer
    producer = db.query(Industry).filter(Industry.id == waste.industry_id).first()
    if not producer:
        return []

    # Find compatible receivers
    receivers = (
        db.query(Industry)
        .filter(
            Industry.type.in_(compatible_types),
            Industry.id != producer.id,
        )
        .all()
    )

    matches = []
    for receiver in receivers:
        distance = haversine(
            producer.location_lat, producer.location_lng,
            receiver.location_lat, receiver.location_lng,
        )

        # Distance gate
        if distance > max_distance:
            continue

        # Economic feasibility
        econ = calculate_net_benefit(
            distance_km=distance,
            quantity_tons=waste.quantity_tons,
            disposal_cost_avoided=waste.disposal_cost,
        )

        # Net benefit gate
        if econ["net_benefit"] <= 0:
            continue

        priority = get_priority_tier(distance, max_distance)

        match = Match(
            waste_id=waste.id,
            producer_id=producer.id,
            receiver_id=receiver.id,
            distance_km=distance,
            transport_cost=econ["transport_cost"],
            reuse_benefit=econ["reuse_benefit"],
            net_benefit=econ["net_benefit"],
            feasibility_status="FEASIBLE",
        )
        db.add(match)
        matches.append((match, priority))

    db.commit()

    # Sort by net_benefit descending
    matches.sort(key=lambda x: x[0].net_benefit, reverse=True)

    # Refresh to get IDs
    for match, _ in matches:
        db.refresh(match)

    return [(m, p) for m, p in matches]
