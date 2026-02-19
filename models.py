import uuid
from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Text, ForeignKey, Enum
)
from sqlalchemy.orm import relationship

from database import Base


class Industry(Base):
    __tablename__ = "industries"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    type = Column(
        Enum("textile", "paper", "power_plant", "brick_cement", "construction",
             name="industry_type"),
        nullable=False,
    )
    location_lat = Column(Float, nullable=False)
    location_lng = Column(Float, nullable=False)
    city = Column(String(100), nullable=False)
    disposal_cost_baseline = Column(Float, default=0.0)
    trust_score = Column(Float, default=50.0)
    # Auth fields
    email = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)

    waste_uploads = relationship("WasteUpload", back_populates="industry")
    certificates = relationship("WasteCertificate", back_populates="industry")


class WasteUpload(Base):
    __tablename__ = "waste_uploads"

    id = Column(Integer, primary_key=True, index=True)
    industry_id = Column(Integer, ForeignKey("industries.id"), nullable=False)
    waste_type = Column(
        Enum("textile_sludge", "cotton_waste", "paper_sludge", "fly_ash",
             name="waste_type_enum"),
        nullable=False,
    )
    quantity_tons = Column(Float, nullable=False)
    moisture_pct = Column(Float, nullable=False)
    pH = Column(Float, nullable=False)
    hazard_classification = Column(String(50), nullable=False)
    disposal_cost = Column(Float, nullable=False)
    lab_report_path = Column(String(500), nullable=True)
    verification_status = Column(
        Enum("PENDING", "VERIFIED", "REJECTED", name="verification_status_enum"),
        default="PENDING",
    )
    rejection_reason_code = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    industry = relationship("Industry", back_populates="waste_uploads")
    certificate = relationship("WasteCertificate", back_populates="waste", uselist=False)
    matches = relationship("Match", back_populates="waste")


class WasteCertificate(Base):
    __tablename__ = "waste_certificates"

    id = Column(Integer, primary_key=True, index=True)
    waste_id = Column(Integer, ForeignKey("waste_uploads.id"), nullable=False)
    industry_id = Column(Integer, ForeignKey("industries.id"), nullable=False)
    trace_id = Column(String(36), default=lambda: str(uuid.uuid4()), unique=True)
    safety_verified = Column(Boolean, default=True)
    certificate_json = Column(Text, nullable=True)
    issued_at = Column(DateTime, default=datetime.utcnow)

    waste = relationship("WasteUpload", back_populates="certificate")
    industry = relationship("Industry", back_populates="certificates")


class Match(Base):
    __tablename__ = "matches"

    id = Column(Integer, primary_key=True, index=True)
    waste_id = Column(Integer, ForeignKey("waste_uploads.id"), nullable=False)
    producer_id = Column(Integer, ForeignKey("industries.id"), nullable=False)
    receiver_id = Column(Integer, ForeignKey("industries.id"), nullable=False)
    distance_km = Column(Float, nullable=False)
    transport_cost = Column(Float, nullable=False)
    reuse_benefit = Column(Float, nullable=False)
    net_benefit = Column(Float, nullable=False)
    feasibility_status = Column(
        Enum("FEASIBLE", "REJECTED", name="feasibility_status_enum"),
        default="FEASIBLE",
    )

    waste = relationship("WasteUpload", back_populates="matches")
    producer = relationship("Industry", foreign_keys=[producer_id])
    receiver = relationship("Industry", foreign_keys=[receiver_id])
    exchange = relationship("Exchange", back_populates="match", uselist=False)


class Exchange(Base):
    __tablename__ = "exchanges"

    id = Column(Integer, primary_key=True, index=True)
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False)
    status = Column(
        Enum("REQUESTED", "ACCEPTED", "IN_TRANSIT", "REUSED",
             name="exchange_status_enum"),
        default="REQUESTED",
    )
    confirmed_at = Column(DateTime, nullable=True)

    match = relationship("Match", back_populates="exchange")


class ESGMetric(Base):
    __tablename__ = "esg_metrics"

    id = Column(Integer, primary_key=True, index=True)
    industry_id = Column(Integer, ForeignKey("industries.id"), nullable=False)
    period = Column(String(20), nullable=False)
    waste_diverted_tons = Column(Float, default=0.0)
    co2_avoided_kg = Column(Float, default=0.0)
    disposal_cost_saved = Column(Float, default=0.0)
    circularity_pct = Column(Float, default=0.0)
    reuse_success_rate = Column(Float, default=0.0)

    industry = relationship("Industry")
