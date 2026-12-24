from datetime import date
from typing import Optional
from sqlalchemy import Boolean, Date, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.mixins import SandboxDataMixin, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Hotel(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, SandboxDataMixin, Base):
    __tablename__ = "hotels"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    destination_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("destinations.id", ondelete="SET NULL"), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    city: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    country: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    address: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    star_rating: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    guest_rating: Mapped[float] = mapped_column(Float, default=4.3, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    amenities: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    images: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    cancellation_policy: Mapped[str] = mapped_column(String(120), default="Free cancellation up to 48 hours before check-in", nullable=False)
    check_in_time: Mapped[str] = mapped_column(String(16), default="15:00", nullable=False)
    check_out_time: Mapped[str] = mapped_column(String(16), default="11:00", nullable=False)
    contact_email: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    contact_phone: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    room_categories: Mapped[list["RoomCategory"]] = relationship("RoomCategory", back_populates="hotel", cascade="all, delete-orphan")
    rooms: Mapped[list["HotelRoom"]] = relationship("HotelRoom", back_populates="hotel", cascade="all, delete-orphan")


class RoomCategory(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "room_categories"

    hotel_id: Mapped[str] = mapped_column(String(36), ForeignKey("hotels.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    base_price: Mapped[float] = mapped_column(Float, nullable=False)
    max_occupancy: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    bed_type: Mapped[str] = mapped_column(String(60), default="Queen", nullable=False)
    size_sqm: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    amenities: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    hotel: Mapped["Hotel"] = relationship("Hotel", back_populates="room_categories")


class HotelRoom(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "hotel_rooms"

    hotel_id: Mapped[str] = mapped_column(String(36), ForeignKey("hotels.id", ondelete="CASCADE"), nullable=False, index=True)
    category_id: Mapped[str] = mapped_column(String(36), ForeignKey("room_categories.id", ondelete="CASCADE"), nullable=False, index=True)
    room_number: Mapped[str] = mapped_column(String(20), nullable=False)
    floor: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    housekeeping_status: Mapped[str] = mapped_column(String(30), default="clean", nullable=False, index=True)
    occupancy_status: Mapped[str] = mapped_column(String(30), default="available", nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    hotel: Mapped["Hotel"] = relationship("Hotel", back_populates="rooms")
    __table_args__ = (UniqueConstraint("hotel_id", "room_number", name="uq_hotel_room_number"),)


class RoomAvailability(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "room_availability"

    room_id: Mapped[str] = mapped_column(String(36), ForeignKey("hotel_rooms.id", ondelete="CASCADE"), nullable=False, index=True)
    stay_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    price_override: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    booking_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)

    __table_args__ = (UniqueConstraint("room_id", "stay_date", name="uq_room_stay_date"),)


class SeasonalRate(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "seasonal_rates"

    hotel_id: Mapped[str] = mapped_column(String(36), ForeignKey("hotels.id", ondelete="CASCADE"), nullable=False, index=True)
    category_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("room_categories.id", ondelete="CASCADE"), nullable=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    multiplier: Mapped[float] = mapped_column(Float, default=1.2, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class HotelReview(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "hotel_reviews"

    hotel_id: Mapped[str] = mapped_column(String(36), ForeignKey("hotels.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    guest_name: Mapped[str] = mapped_column(String(120), nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    comment: Mapped[str] = mapped_column(Text, nullable=False)
    sentiment_label: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    moderation_status: Mapped[str] = mapped_column(String(30), default="approved", nullable=False)


class HousekeepingTask(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "housekeeping_tasks"

    hotel_id: Mapped[str] = mapped_column(String(36), ForeignKey("hotels.id", ondelete="CASCADE"), nullable=False, index=True)
    room_id: Mapped[str] = mapped_column(String(36), ForeignKey("hotel_rooms.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_to: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    task_type: Mapped[str] = mapped_column(String(40), default="turnover", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
