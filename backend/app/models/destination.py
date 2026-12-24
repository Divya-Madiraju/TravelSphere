from typing import Optional
from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.mixins import SandboxDataMixin, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Country(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "countries"

    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    iso_code: Mapped[str] = mapped_column(String(3), unique=True, nullable=False)
    region: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    currency: Mapped[str] = mapped_column(String(10), default="USD", nullable=False)
    language: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)

    cities: Mapped[list["City"]] = relationship("City", back_populates="country", cascade="all, delete-orphan")


class City(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "cities"

    country_id: Mapped[str] = mapped_column(String(36), ForeignKey("countries.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    timezone: Mapped[str] = mapped_column(String(64), default="UTC", nullable=False)

    country: Mapped["Country"] = relationship("Country", back_populates="cities")
    __table_args__ = (UniqueConstraint("country_id", "name", name="uq_city_country_name"),)


class Destination(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, SandboxDataMixin, Base):
    __tablename__ = "destinations"

    city_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("cities.id", ondelete="SET NULL"), nullable=True)
    name: Mapped[str] = mapped_column(String(140), nullable=False, index=True)
    country_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    city_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(60), default="leisure", nullable=False, index=True)
    best_season: Mapped[str] = mapped_column(String(60), default="year_round", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    cultural_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    average_daily_budget: Mapped[float] = mapped_column(Float, default=150.0, nullable=False)
    rating: Mapped[float] = mapped_column(Float, default=4.5, nullable=False)
    popularity_score: Mapped[float] = mapped_column(Float, default=75.0, nullable=False)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    attractions: Mapped[list["Attraction"]] = relationship("Attraction", back_populates="destination", cascade="all, delete-orphan")


class Attraction(UUIDPrimaryKeyMixin, TimestampMixin, SandboxDataMixin, Base):
    __tablename__ = "attractions"

    destination_id: Mapped[str] = mapped_column(String(36), ForeignKey("destinations.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(String(60), default="landmark", nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    entry_fee: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    duration_hours: Mapped[float] = mapped_column(Float, default=2.0, nullable=False)
    rating: Mapped[float] = mapped_column(Float, default=4.5, nullable=False)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    destination: Mapped["Destination"] = relationship("Destination", back_populates="attractions")


class DestinationReview(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "destination_reviews"

    destination_id: Mapped[str] = mapped_column(String(36), ForeignKey("destinations.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewer_name: Mapped[str] = mapped_column(String(120), nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    comment: Mapped[str] = mapped_column(Text, nullable=False)
    moderation_status: Mapped[str] = mapped_column(String(30), default="approved", nullable=False)
