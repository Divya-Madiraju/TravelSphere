from datetime import date
from typing import Optional
from sqlalchemy import Date, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base
from app.models.mixins import SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class TravelDocument(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """Stores metadata & restricted references to travel documents (passports, visas, vouchers, insurance)."""

    __tablename__ = "travel_documents"

    organization_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    booking_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("bookings.id", ondelete="SET NULL"), nullable=True)
    document_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)  # passport, visa, insurance, ticket, voucher, permit
    document_number_masked: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    issuing_country: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    expiry_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(30), default="valid", nullable=False)
    storage_key: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class VisaApplication(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Tracks visa assistance requests (TravelSphere does not issue official government visas)."""

    __tablename__ = "visa_applications"

    organization_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    applicant_name: Mapped[str] = mapped_column(String(140), nullable=False)
    destination_country: Mapped[str] = mapped_column(String(100), nullable=False)
    visa_type: Mapped[str] = mapped_column(String(60), default="tourist", nullable=False)
    intended_travel_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="draft", nullable=False, index=True)  # draft, submitted, under_review, approved, rejected
    service_fee: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class InsuranceRecord(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Tracks third-party travel insurance records (TravelSphere does not underwrite policies)."""

    __tablename__ = "insurance_records"

    organization_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    booking_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("bookings.id", ondelete="SET NULL"), nullable=True)
    provider_name: Mapped[str] = mapped_column(String(140), nullable=False)
    policy_reference: Mapped[str] = mapped_column(String(80), nullable=False)
    coverage_type: Mapped[str] = mapped_column(String(80), default="comprehensive", nullable=False)
    coverage_amount: Mapped[float] = mapped_column(Float, default=50000.0, nullable=False)
    premium_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    valid_from: Mapped[date] = mapped_column(Date, nullable=False)
    valid_until: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="active", nullable=False)
