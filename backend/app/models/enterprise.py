from datetime import date
from typing import Optional
from sqlalchemy import Boolean, Date, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base
from app.models.mixins import SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class CorporateAccount(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "corporate_accounts"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    company_name: Mapped[str] = mapped_column(String(160), nullable=False)
    account_code: Mapped[str] = mapped_column(String(40), nullable=False)
    annual_budget: Mapped[float] = mapped_column(Float, default=100000.0, nullable=False)
    spent_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    policy_max_hotel_nightly: Mapped[float] = mapped_column(Float, default=350.0, nullable=False)
    policy_max_flight_fare: Mapped[float] = mapped_column(Float, default=1200.0, nullable=False)
    requires_approval_above: Mapped[float] = mapped_column(Float, default=1500.0, nullable=False)
    contact_email: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class ApprovalRequest(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "approval_requests"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    corporate_account_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("corporate_accounts.id", ondelete="SET NULL"), nullable=True)
    requester_name: Mapped[str] = mapped_column(String(140), nullable=False)
    request_type: Mapped[str] = mapped_column(String(40), default="booking", nullable=False)
    reference_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    reason: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False, index=True)
    decided_by: Mapped[Optional[str]] = mapped_column(String(140), nullable=True)


class GroupTrip(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "group_trips"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    organizer_name: Mapped[str] = mapped_column(String(140), nullable=False)
    destination: Mapped[str] = mapped_column(String(140), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    headcount: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    group_discount_pct: Mapped[float] = mapped_column(Float, default=10.0, nullable=False)
    estimated_total: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="planning", nullable=False)


class MarketingCampaign(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "marketing_campaigns"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    channel: Mapped[str] = mapped_column(String(40), default="email", nullable=False)
    target_segment: Mapped[str] = mapped_column(String(40), default="all", nullable=False)
    budget: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    conversions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    revenue_attributed: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="active", nullable=False)


class AffiliatePartner(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "affiliate_partners"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    commission_percent: Mapped[float] = mapped_column(Float, default=8.0, nullable=False)
    referrals_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_commission_earned: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class TravelVoucher(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "travel_vouchers"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    voucher_type: Mapped[str] = mapped_column(String(30), default="discount", nullable=False)  # discount, gift_package, credit
    discount_value: Mapped[float] = mapped_column(Float, nullable=False)
    is_percent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    min_booking_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    max_redemptions: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    times_redeemed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    expires_on: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class TourismEvent(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "tourism_events"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    category: Mapped[str] = mapped_column(String(50), default="festival", nullable=False)
    event_date: Mapped[date] = mapped_column(Date, nullable=False)
    expected_attendance: Mapped[int] = mapped_column(Integer, default=1000, nullable=False)
    ticket_price: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="upcoming", nullable=False)


class KnowledgeArticle(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "knowledge_articles"

    organization_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    category: Mapped[str] = mapped_column(String(60), default="general", nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    tags: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class ComplianceRecord(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "compliance_records"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    framework: Mapped[str] = mapped_column(String(60), default="GDPR", nullable=False)
    owner: Mapped[str] = mapped_column(String(120), default="Compliance Team", nullable=False)
    due_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="compliant", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class BudgetPlan(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "budget_plans"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    fiscal_year: Mapped[int] = mapped_column(Integer, nullable=False)
    department: Mapped[str] = mapped_column(String(80), default="Operations", nullable=False)
    allocated_amount: Mapped[float] = mapped_column(Float, nullable=False)
    actual_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class Franchise(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "franchises"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    region: Mapped[str] = mapped_column(String(100), nullable=False)
    owner_name: Mapped[str] = mapped_column(String(140), nullable=False)
    royalty_percent: Mapped[float] = mapped_column(Float, default=7.0, nullable=False)
    revenue_ytd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
