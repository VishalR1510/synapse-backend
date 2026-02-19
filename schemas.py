from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


# ── Auth ──────────────────────────────────────────────
class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str
    type: str
    location_lat: float
    location_lng: float
    city: str
    disposal_cost_baseline: float = 0.0


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class IndustryResponse(BaseModel):
    id: int
    name: str
    type: str
    location_lat: float
    location_lng: float
    city: str
    disposal_cost_baseline: float
    trust_score: float
    email: str

    class Config:
        from_attributes = True


# ── Certificate ───────────────────────────────────────
class CertificateResponse(BaseModel):
    id: int
    waste_id: int
    trace_id: str
    safety_verified: bool
    issued_at: datetime

    class Config:
        from_attributes = True


# ── Waste ─────────────────────────────────────────────
class WasteUploadResponse(BaseModel):
    id: int
    industry_id: int
    waste_type: str
    quantity_tons: float
    moisture_pct: float
    pH: float
    hazard_classification: str
    disposal_cost: float
    lab_report_path: Optional[str] = None
    verification_status: str
    rejection_message: Optional[str] = None  # user-facing mapped message only
    created_at: datetime

    class Config:
        from_attributes = True


class WasteStatusResponse(BaseModel):
    id: int
    verification_status: str
    rejection_message: Optional[str] = None
    certificate: Optional[CertificateResponse] = None

    class Config:
        from_attributes = True


# ── Match ─────────────────────────────────────────────
class MatchResponse(BaseModel):
    id: int
    waste_id: int
    producer_id: int
    receiver_id: int
    receiver_name: Optional[str] = None
    receiver_city: Optional[str] = None
    receiver_type: Optional[str] = None
    distance_km: float
    transport_cost: float
    reuse_benefit: float
    net_benefit: float
    feasibility_status: str
    priority_tier: Optional[str] = None

    class Config:
        from_attributes = True


# ── Exchange ──────────────────────────────────────────
class ExchangeRequest(BaseModel):
    match_id: int


class ExchangeStatusUpdate(BaseModel):
    status: str


class ExchangeResponse(BaseModel):
    id: int
    match_id: int
    status: str
    confirmed_at: Optional[datetime] = None
    waste_type: Optional[str] = None
    producer_name: Optional[str] = None
    receiver_name: Optional[str] = None
    quantity_tons: Optional[float] = None
    net_benefit: Optional[float] = None

    class Config:
        from_attributes = True


# ── ESG ───────────────────────────────────────────────
class ESGDashboardResponse(BaseModel):
    waste_diverted_tons: float
    co2_avoided_kg: float
    disposal_cost_saved: float
    circularity_pct: float
    reuse_success_rate: float
    monthly_data: List[dict] = []


class ESGIndustryResponse(BaseModel):
    industry_id: int
    industry_name: str
    waste_diverted_tons: float
    co2_avoided_kg: float
    disposal_cost_saved: float
    circularity_pct: float
    reuse_success_rate: float
    total_uploads: int
    verified_count: int
    reused_count: int

    class Config:
        from_attributes = True


# ── Profile ───────────────────────────────────────────
class ProfileUpdate(BaseModel):
    disposal_cost_baseline: Optional[float] = None
    name: Optional[str] = None


class ProfileResponse(BaseModel):
    id: int
    name: str
    type: str
    city: str
    location_lat: float
    location_lng: float
    disposal_cost_baseline: float
    trust_score: float
    email: str
    total_uploads: int = 0
    verified_count: int = 0
    reused_count: int = 0

    class Config:
        from_attributes = True
