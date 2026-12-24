from datetime import date, datetime
from typing import Optional
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.mixins import SandboxDataMixin, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class CancellationPolicy(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "cancellation_policies"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    free_cancel_hours: Mapped[int] = mapped_column(Integer, default=48, nullable=False)
    penalty_percent_before: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    penalty_percent_after: Mapped[float] = mapped_column(Float, default=25.0, nullable=False)
    no_show_penalty_percent: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class Booking(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, SandboxDataMixin, Base):
    __tablename__ = "bookings"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    customer_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True, index=True)
    assigned_agent_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    branch_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True)
    cancellation_policy_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("cancellation_policies.id", ondelete="SET NULL"), nullable=True)

    reference_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    idempotency_key: Mapped[Optional[str]] = mapped_column(String(80), nullable=True, index=True)
    booking_type: Mapped[str] = mapped_column(String(40), default="individual", nullable=False)  # individual, family, group, corporate, multi_destination
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)
    currency: Mapped[str] = mapped_column(String(10), default="USD", nullable=False)
    subtotal: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    tax_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    discount_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    total_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    paid_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    cancellation_fee: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    refunded_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    travel_start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True, index=True)
    travel_end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    corporate_account_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    extra_metadata: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    items: Mapped[list["BookingItem"]] = relationship("BookingItem", back_populates="booking", cascade="all, delete-orphan", lazy="selectin")
    passengers: Mapped[list["BookingPassenger"]] = relationship("BookingPassenger", back_populates="booking", cascade="all, delete-orphan", lazy="selectin")
    events: Mapped[list["BookingEvent"]] = relationship("BookingEvent", back_populates="booking", cascade="all, delete-orphan")

    __table_args__ = (UniqueConstraint("organization_id", "idempotency_key", name="uq_booking_org_idempotency"),)


class BookingItem(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "booking_items"

    booking_id: Mapped[str] = mapped_column(String(36), ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False, index=True)
    service_type: Mapped[str] = mapped_column(String(40), nullable=False)  # hotel, flight, tour, transport, activity, package
    service_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    total_price: Mapped[float] = mapped_column(Float, nullable=False)
    start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    details: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    is_sandbox: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    booking: Mapped["Booking"] = relationship("Booking", back_populates="items")


class BookingPassenger(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "booking_passengers"

    booking_id: Mapped[str] = mapped_column(String(36), ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(140), nullable=False)
    passenger_type: Mapped[str] = mapped_column(String(20), default="adult", nullable=False)  # adult, child, infant
    email: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    nationality: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    seat_preference: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    meal_preference: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)

    booking: Mapped["Booking"] = relationship("Booking", back_populates="passengers")


class BookingEvent(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "booking_events"

    booking_id: Mapped[str] = mapped_column(String(36), ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(60), nullable=False)
    from_status: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    to_status: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    actor_user_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    message: Mapped[str] = mapped_column(Text, default="", nullable=False)
    occurred_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    booking: Mapped["Booking"] = relationship("Booking", back_populates="events")
