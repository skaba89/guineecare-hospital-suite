from app.core.datetime import utcnow
from datetime import datetime
from uuid import uuid4

from sqlalchemy import Column, DateTime, Float, ForeignKey, String, UniqueConstraint

from app.db.base import Base


class TariffItem(Base):
    __tablename__ = "tariff_items"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    facility_id = Column(String(36), ForeignKey('facilities.id'), nullable=False, index=True)
    code = Column(String(100), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    category = Column(String(100), nullable=False)
    unit_price = Column(Float, nullable=False)
    status = Column(String(50), default="ACTIVE", nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    facility_id = Column(String(36), ForeignKey('facilities.id'), nullable=False, index=True)
    patient_id = Column(String(36), ForeignKey('patients.id'), nullable=False, index=True)
    admission_id = Column(String(36), ForeignKey('admissions.id'), nullable=True, index=True)
    invoice_number = Column(String(100), unique=True, index=True, nullable=False)
    description = Column(String(255), nullable=True)
    net_amount = Column(Float, default=0, nullable=False)
    paid_amount = Column(Float, default=0, nullable=False)
    balance_due = Column(Float, default=0, nullable=False)
    status = Column(String(50), default="DRAFT", nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    # v2.4.0 — Phase 4 : annulation contrôlée de facture
    cancellation_reason = Column(String(500), nullable=True)
    cancelled_at = Column(DateTime, nullable=True)
    cancelled_by = Column(String(36), nullable=True)


class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (UniqueConstraint("invoice_id", "idempotency_key", name="uq_payment_invoice_idempotency"),)
    idempotency_key = Column(String(128), nullable=True)

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    facility_id = Column(String(36), ForeignKey('facilities.id'), nullable=False, index=True)
    invoice_id = Column(String(36), ForeignKey('invoices.id'), nullable=False, index=True)
    amount = Column(Float, nullable=False)
    payment_method = Column(String(50), nullable=False)
    status = Column(String(50), default="COMPLETED", nullable=False)
    received_by = Column(String(36), nullable=True)
    received_at = Column(DateTime, default=utcnow, nullable=False)
