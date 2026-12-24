from datetime import datetime
from typing import Optional
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.mixins import SandboxDataMixin, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Airline(UUIDPrimaryKeyMixin, TimestampMixin, SandboxDataMixin, Base):
    __tablename__ = "airlines"

    name: Mapped[str] = mapped_column(String(140), unique=True, nullable=False)
    iata_code: Mapped[str] = mapped_column(String(3), unique=True, nullable=False, index=True)
    country: Mapped[str] = mapped_column(String(100), default="Global", nullable=False)
    alliance: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    flights: Mapped[list["Flight"]] = relationship("Flight", back_populates="airline")


class Flight(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, SandboxDataMixin, Base):
    __tablename__ = "flights"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    airline_id: Mapped[str] = mapped_column(String(36), ForeignKey("airlines.id", ondelete="RESTRICT"), nullable=False, index=True)
    flight_number: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    origin_code: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    origin_city: Mapped[str] = mapped_column(String(100), nullable=False)
    destination_code: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    destination_city: Mapped[str] = mapped_column(String(100), nullable=False)
    departure_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    arrival_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    aircraft: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    cabin_class: Mapped[str] = mapped_column(String(30), default="economy", nullable=False)
    fare_price: Mapped[float] = mapped_column(Float, nullable=False)
    seats_total: Mapped[int] = mapped_column(Integer, default=180, nullable=False)
    seats_available: Mapped[int] = mapped_column(Integer, default=180, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="scheduled", nullable=False, index=True)

    airline: Mapped["Airline"] = relationship("Airline", back_populates="flights")


class TransportProvider(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, SandboxDataMixin, Base):
    __tablename__ = "transport_providers"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    service_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)  # taxi, rental, bus, train, transfer, private
    city: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    country: Mapped[str] = mapped_column(String(100), nullable=False)
    contact_email: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    contact_phone: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    base_rate: Mapped[float] = mapped_column(Float, default=50.0, nullable=False)
    rating: Mapped[float] = mapped_column(Float, default=4.4, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Vehicle(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "vehicles"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    provider_id: Mapped[str] = mapped_column(String(36), ForeignKey("transport_providers.id", ondelete="CASCADE"), nullable=False, index=True)
    registration_no: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    vehicle_type: Mapped[str] = mapped_column(String(50), nullable=False)  # sedan, suv, van, coach, rail_car
    make_model: Mapped[str] = mapped_column(String(120), nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    daily_rate: Mapped[float] = mapped_column(Float, default=80.0, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="available", nullable=False)


class Driver(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "drivers"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    provider_id: Mapped[str] = mapped_column(String(36), ForeignKey("transport_providers.id", ondelete="CASCADE"), nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    license_number: Mapped[str] = mapped_column(String(60), nullable=False)
    phone: Mapped[str] = mapped_column(String(40), nullable=False)
    languages: Mapped[str] = mapped_column(String(120), default="English", nullable=False)
    rating: Mapped[float] = mapped_column(Float, default=4.7, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="available", nullable=False)


class VehicleMaintenanceRecord(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "vehicle_maintenance_records"

    vehicle_id: Mapped[str] = mapped_column(String(36), ForeignKey("vehicles.id", ondelete="CASCADE"), nullable=False, index=True)
    service_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    service_type: Mapped[str] = mapped_column(String(80), nullable=False)
    cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class TransferSchedule(UUIDPrimaryKeyMixin, TimestampMixin, SandboxDataMixin, Base):
    __tablename__ = "transfer_schedules"

    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    provider_id: Mapped[str] = mapped_column(String(36), ForeignKey("transport_providers.id", ondelete="CASCADE"), nullable=False, index=True)
    vehicle_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("vehicles.id", ondelete="SET NULL"), nullable=True)
    driver_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("drivers.id", ondelete="SET NULL"), nullable=True)
    booking_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    service_type: Mapped[str] = mapped_column(String(40), default="airport_transfer", nullable=False)
    pickup_location: Mapped[str] = mapped_column(String(180), nullable=False)
    dropoff_location: Mapped[str] = mapped_column(String(180), nullable=False)
    pickup_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    passengers: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="scheduled", nullable=False)
