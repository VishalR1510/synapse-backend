from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func

from database import get_db
from auth import hash_password, verify_password, create_access_token, get_current_user
from models import Industry, WasteUpload, Match, Exchange
from schemas import (
    RegisterRequest, LoginRequest, TokenResponse, IndustryResponse,
    ProfileUpdate, ProfileResponse,
)

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=TokenResponse)
def register(body: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(Industry).filter(Industry.email == body.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    industry = Industry(
        name=body.name,
        email=body.email,
        hashed_password=hash_password(body.password),
        type=body.type,
        location_lat=body.location_lat,
        location_lng=body.location_lng,
        city=body.city,
        disposal_cost_baseline=body.disposal_cost_baseline,
        trust_score=50.0,
    )
    db.add(industry)
    db.commit()
    db.refresh(industry)

    token = create_access_token(data={"sub": str(industry.id)})
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(Industry).filter(Industry.email == body.email).first()
    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    token = create_access_token(data={"sub": str(user.id)})
    return TokenResponse(access_token=token)


@router.get("/me", response_model=ProfileResponse)
def get_profile(
    db: Session = Depends(get_db),
    current_user: Industry = Depends(get_current_user),
):
    total_uploads = (
        db.query(func.count(WasteUpload.id))
        .filter(WasteUpload.industry_id == current_user.id)
        .scalar() or 0
    )
    verified_count = (
        db.query(func.count(WasteUpload.id))
        .filter(
            WasteUpload.industry_id == current_user.id,
            WasteUpload.verification_status == "VERIFIED",
        )
        .scalar() or 0
    )
    reused_count = (
        db.query(func.count(Exchange.id))
        .join(Match, Match.id == Exchange.match_id)
        .filter(
            Exchange.status == "REUSED",
            (Match.producer_id == current_user.id) | (Match.receiver_id == current_user.id),
        )
        .scalar() or 0
    )

    return ProfileResponse(
        id=current_user.id,
        name=current_user.name,
        type=current_user.type,
        city=current_user.city,
        location_lat=current_user.location_lat,
        location_lng=current_user.location_lng,
        disposal_cost_baseline=current_user.disposal_cost_baseline,
        trust_score=current_user.trust_score,
        email=current_user.email,
        total_uploads=total_uploads,
        verified_count=verified_count,
        reused_count=reused_count,
    )


@router.patch("/me", response_model=ProfileResponse)
def update_profile(
    body: ProfileUpdate,
    db: Session = Depends(get_db),
    current_user: Industry = Depends(get_current_user),
):
    if body.disposal_cost_baseline is not None:
        current_user.disposal_cost_baseline = body.disposal_cost_baseline
    if body.name is not None:
        current_user.name = body.name
    db.commit()
    db.refresh(current_user)

    return get_profile(db=db, current_user=current_user)
