from datetime import date
from typing import Optional
from sqlalchemy import Boolean, Date, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base
from app.models.mixins import SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Supplier(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "suppliers"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    supplier_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)  # airline, hotel, transport, tour_operator, experience
    country: Mapped[str] = mapped_column(String(100), nullable=False)
    contact_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    contact_email: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    contact_phone: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    commission_rate: Mapped[float] = mapped_column(Float, default=10.0, nullable=False)
    rating: Mapped[float] = mapped_column(Float, default=4.5, nullable=False)
    reliability_score: Mapped[float] = mapped_column(Float, default=92.0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class SupplierContract(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "supplier_contracts"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    supplier_id: Mapped[str] = mapped_column(String(36), ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False, index=True)
    contract_code: Mapped[str] = mapped_column(String(60), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    base_rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    commission_percent: Mapped[float] = mapped_column(Float, default=10.0, nullable=False)
    payment_terms: Mapped[str] = mapped_column(String(80), default="Net 30", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="active", nullable=False)
    terms_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
