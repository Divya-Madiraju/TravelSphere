from datetime import date
from typing import Optional
from sqlalchemy import Boolean, Date, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.mixins import SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Itinerary(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "itineraries"

    organization_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    booking_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("bookings.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    destinations_csv: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    budget_limit: Mapped[float] = mapped_column(Float, default=2500.0, nullable=False)
    estimated_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    travelers_count: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    share_token: Mapped[Optional[str]] = mapped_column(String(64), unique=True, nullable=True, index=True)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    days: Mapped[list["ItineraryDay"]] = relationship("ItineraryDay", back_populates="itinerary", cascade="all, delete-orphan", lazy="selectin")


class ItineraryDay(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "itinerary_days"

    itinerary_id: Mapped[str] = mapped_column(String(36), ForeignKey("itineraries.id", ondelete="CASCADE"), nullable=False, index=True)
    day_number: Mapped[int] = mapped_column(Integer, nullable=False)
    plan_date: Mapped[date] = mapped_column(Date, nullable=False)
    city: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    theme: Mapped[Optional[str]] = mapped_column(String(140), nullable=True)

    itinerary: Mapped["Itinerary"] = relationship("Itinerary", back_populates="days")
    items: Mapped[list["ItineraryItem"]] = relationship("ItineraryItem", back_populates="day", cascade="all, delete-orphan", lazy="selectin")


class ItineraryItem(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "itinerary_items"

    day_id: Mapped[str] = mapped_column(String(36), ForeignKey("itinerary_days.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    category: Mapped[str] = mapped_column(String(40), default="activity", nullable=False)  # activity, hotel, transport, dining, sightseeing
    location: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    start_time: Mapped[str] = mapped_column(String(5), default="09:00", nullable=False)  # HH:MM
    end_time: Mapped[str] = mapped_column(String(5), default="11:00", nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=120, nullable=False)
    estimated_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    sequence_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    day: Mapped["ItineraryDay"] = relationship("ItineraryDay", back_populates="items")
