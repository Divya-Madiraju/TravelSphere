from datetime import date
from typing import Optional
from sqlalchemy import Boolean, Date, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.mixins import SandboxDataMixin, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class TourGuide(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "tour_guides"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    languages: Mapped[str] = mapped_column(String(180), default="English", nullable=False)
    specialty: Mapped[str] = mapped_column(String(100), default="cultural", nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    rating: Mapped[float] = mapped_column(Float, default=4.8, nullable=False)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class TourPackage(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, SandboxDataMixin, Base):
    __tablename__ = "tour_packages"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    destination_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("destinations.id", ondelete="SET NULL"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(50), default="family", nullable=False, index=True)
    scope: Mapped[str] = mapped_column(String(30), default="international", nullable=False)  # domestic, international
    duration_days: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    base_price: Mapped[float] = mapped_column(Float, nullable=False)
    cost_per_guest: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    discount_percent: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    max_capacity: Mapped[int] = mapped_column(Integer, default=20, nullable=False)
    is_private: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    inclusions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    highlights: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    rating: Mapped[float] = mapped_column(Float, default=4.6, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    schedules: Mapped[list["TourSchedule"]] = relationship("TourSchedule", back_populates="package", cascade="all, delete-orphan")


class TourSchedule(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "tour_schedules"

    package_id: Mapped[str] = mapped_column(String(36), ForeignKey("tour_packages.id", ondelete="CASCADE"), nullable=False, index=True)
    guide_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("tour_guides.id", ondelete="SET NULL"), nullable=True)
    start_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, default=20, nullable=False)
    booked_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="open", nullable=False)

    package: Mapped["TourPackage"] = relationship("TourPackage", back_populates="schedules")


class TourReview(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "tour_reviews"

    package_id: Mapped[str] = mapped_column(String(36), ForeignKey("tour_packages.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewer_name: Mapped[str] = mapped_column(String(120), nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[str] = mapped_column(Text, nullable=False)
    sentiment_label: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    moderation_status: Mapped[str] = mapped_column(String(30), default="approved", nullable=False)
