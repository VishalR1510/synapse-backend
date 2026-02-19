import uuid
import json
from datetime import datetime
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from database import engine, SessionLocal, Base
from models import Industry, WasteUpload, WasteCertificate, Match, Exchange, ESGMetric
from auth import hash_password

from routers import waste, matches, exchanges, esg
from routers.auth_router import router as auth_router


def seed_data(db: Session):
    """Seed the database with initial data if empty."""
    if db.query(Industry).count() > 0:
        return

    # ── 7 Industries ──────────────────────────────────
    industries = [
        Industry(
            name="Surat Textile Mills",
            type="textile",
            location_lat=21.1702,
            location_lng=72.8311,
            city="Surat",
            disposal_cost_baseline=3500.0,
            trust_score=75.0,
            email="surat.textile@synapse.io",
            hashed_password=hash_password("password123"),
        ),
        Industry(
            name="Ahmedabad Weavers Co.",
            type="textile",
            location_lat=23.0225,
            location_lng=72.5714,
            city="Ahmedabad",
            disposal_cost_baseline=3200.0,
            trust_score=68.0,
            email="ahmedabad.textile@synapse.io",
            hashed_password=hash_password("password123"),
        ),
        Industry(
            name="Rajkot Fabric Works",
            type="textile",
            location_lat=22.3039,
            location_lng=70.8022,
            city="Rajkot",
            disposal_cost_baseline=3000.0,
            trust_score=60.0,
            email="rajkot.textile@synapse.io",
            hashed_password=hash_password("password123"),
        ),
        Industry(
            name="Gujarat Brick & Cement Ltd.",
            type="brick_cement",
            location_lat=21.2000,
            location_lng=72.8500,
            city="Surat",
            disposal_cost_baseline=2800.0,
            trust_score=80.0,
            email="gujarat.brick@synapse.io",
            hashed_password=hash_password("password123"),
        ),
        Industry(
            name="Navsari Construction Materials",
            type="brick_cement",
            location_lat=20.9467,
            location_lng=72.9520,
            city="Navsari",
            disposal_cost_baseline=2500.0,
            trust_score=72.0,
            email="navsari.brick@synapse.io",
            hashed_password=hash_password("password123"),
        ),
        Industry(
            name="Surat Paper Industries",
            type="paper",
            location_lat=21.1950,
            location_lng=72.8190,
            city="Surat",
            disposal_cost_baseline=2200.0,
            trust_score=65.0,
            email="surat.paper@synapse.io",
            hashed_password=hash_password("password123"),
        ),
        Industry(
            name="Vadodara Power Corp.",
            type="power_plant",
            location_lat=22.3072,
            location_lng=73.1812,
            city="Vadodara",
            disposal_cost_baseline=4000.0,
            trust_score=85.0,
            email="vadodara.power@synapse.io",
            hashed_password=hash_password("password123"),
        ),
    ]
    db.add_all(industries)
    db.commit()
    for ind in industries:
        db.refresh(ind)

    # ── 5 Waste Uploads ──────────────────────────────
    uploads = [
        # VERIFIED - textile sludge from Surat Textile
        WasteUpload(
            industry_id=industries[0].id,
            waste_type="textile_sludge",
            quantity_tons=50.0,
            moisture_pct=35.0,
            pH=7.2,
            hazard_classification="non-hazardous",
            disposal_cost=3500.0,
            lab_report_path="uploads/seed_report_1.pdf",
            verification_status="VERIFIED",
            rejection_reason_code=None,
            created_at=datetime(2026, 1, 15),
        ),
        # VERIFIED - fly ash from Vadodara Power
        WasteUpload(
            industry_id=industries[6].id,
            waste_type="fly_ash",
            quantity_tons=120.0,
            moisture_pct=15.0,
            pH=8.1,
            hazard_classification="non-hazardous",
            disposal_cost=4000.0,
            lab_report_path="uploads/seed_report_2.pdf",
            verification_status="VERIFIED",
            rejection_reason_code=None,
            created_at=datetime(2026, 1, 20),
        ),
        # REJECTED - pH out of range
        WasteUpload(
            industry_id=industries[1].id,
            waste_type="cotton_waste",
            quantity_tons=30.0,
            moisture_pct=40.0,
            pH=5.2,
            hazard_classification="non-hazardous",
            disposal_cost=3200.0,
            lab_report_path="uploads/seed_report_3.pdf",
            verification_status="REJECTED",
            rejection_reason_code="pH_out_of_range",
            created_at=datetime(2026, 1, 22),
        ),
        # REJECTED - moisture too high
        WasteUpload(
            industry_id=industries[2].id,
            waste_type="paper_sludge",
            quantity_tons=25.0,
            moisture_pct=65.0,
            pH=7.5,
            hazard_classification="non-hazardous",
            disposal_cost=3000.0,
            lab_report_path="uploads/seed_report_4.pdf",
            verification_status="REJECTED",
            rejection_reason_code="moisture_too_high",
            created_at=datetime(2026, 2, 1),
        ),
        # VERIFIED - cotton waste from Ahmedabad
        WasteUpload(
            industry_id=industries[1].id,
            waste_type="cotton_waste",
            quantity_tons=40.0,
            moisture_pct=28.0,
            pH=7.0,
            hazard_classification="non-hazardous",
            disposal_cost=3200.0,
            lab_report_path="uploads/seed_report_5.pdf",
            verification_status="VERIFIED",
            rejection_reason_code=None,
            created_at=datetime(2026, 2, 5),
        ),
    ]
    db.add_all(uploads)
    db.commit()
    for u in uploads:
        db.refresh(u)

    # Certificates for verified uploads
    for u in [uploads[0], uploads[1], uploads[4]]:
        cert = WasteCertificate(
            waste_id=u.id,
            industry_id=u.industry_id,
            trace_id=uuid.uuid4(),
            safety_verified=True,
            certificate_json=json.dumps({
                "waste_type": u.waste_type,
                "quantity_tons": u.quantity_tons,
                "verified_at": u.created_at.isoformat(),
                "safety_verified": True,
            }),
            issued_at=u.created_at,
        )
        db.add(cert)
    db.commit()

    # ── 2 Feasible Matches ───────────────────────────
    match1 = Match(
        waste_id=uploads[0].id,
        producer_id=industries[0].id,  # Surat Textile
        receiver_id=industries[3].id,  # Gujarat Brick
        distance_km=4.5,
        transport_cost=900.0,
        reuse_benefit=215000.0,
        net_benefit=189100.0,
        feasibility_status="FEASIBLE",
    )
    match2 = Match(
        waste_id=uploads[1].id,
        producer_id=industries[6].id,  # Vadodara Power
        receiver_id=industries[3].id,  # Gujarat Brick
        distance_km=130.0,
        transport_cost=62400.0,
        reuse_benefit=576000.0,
        net_benefit=453600.0,
        feasibility_status="FEASIBLE",
    )
    db.add_all([match1, match2])
    db.commit()
    db.refresh(match1)
    db.refresh(match2)

    # ── 1 REUSED Exchange ─────────────────────────────
    exchange = Exchange(
        match_id=match1.id,
        status="REUSED",
        confirmed_at=datetime(2026, 2, 10),
    )
    db.add(exchange)
    db.commit()

    # ── ESG Baseline ──────────────────────────────────
    esg_metric = ESGMetric(
        industry_id=industries[0].id,
        period="2026-Q1",
        waste_diverted_tons=50.0,
        co2_avoided_kg=60000.0,
        disposal_cost_saved=175000.0,
        circularity_pct=55.6,
        reuse_success_rate=50.0,
    )
    db.add(esg_metric)
    db.commit()

    print("✅ Seed data loaded: 7 industries, 5 uploads, 2 matches, 1 REUSED exchange")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_data(db)
    finally:
        db.close()
    yield
    # Shutdown (nothing needed)


app = FastAPI(
    title="Synapse — Industrial Symbiosis Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router)
app.include_router(waste.router)
app.include_router(matches.router)
app.include_router(exchanges.router)
app.include_router(esg.router)


@app.get("/")
def root():
    return {"message": "Synapse API is running", "version": "1.0.0"}
