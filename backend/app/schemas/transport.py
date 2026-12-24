from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class AirlineCreate(BaseModel):
    name: str
    iata_code: str = Field(min_length=2, max_length=3)
    country: str = "Global"
    alliance: Optional[str] = None
    is_sandbox: bool = False


class AirlineResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    iata_code: str
    country: str
    alliance: Optional[str] = None
    is_active: bool
    is_sandbox: bool


class FlightCreate(BaseModel):
    airline_id: str
    flight_number: str
    origin_code: str = Field(min_length=3, max_length=10)
    origin_city: str
    destination_code: str = Field(min_length=3, max_length=10)
    destination_city: str
    departure_at: datetime
    arrival_at: datetime
    duration_minutes: int = Field(gt=0)
    aircraft: Optional[str] = None
    cabin_class: str = "economy"
    fare_price: float = Field(gt=0)
    seats_total: int = Field(default=180, gt=0)
    is_sandbox: bool = False


class FlightResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    organization_id: str
    airline_id: str
    flight_number: str
    origin_code: str
    origin_city: str
    destination_code: str
    destination_city: str
    departure_at: datetime
    arrival_at: datetime
    duration_minutes: int
    aircraft: Optional[str] = None
    cabin_class: str
    fare_price: float
    seats_total: int
    seats_available: int
    status: str
    is_sandbox: bool


class TransportProviderCreate(BaseModel):
    name: str
    service_type: str
    city: str
    country: str
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    base_rate: float = Field(default=50.0, ge=0)
    is_sandbox: bool = False


class TransportProviderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    organization_id: str
    name: str
    service_type: str
    city: str
    country: str
    base_rate: float
    rating: float
    is_active: bool
    is_sandbox: bool


class VehicleCreate(BaseModel):
    provider_id: str
    registration_no: str
    vehicle_type: str
    make_model: str
    capacity: int = Field(default=4, ge=1)
    daily_rate: float = Field(default=80.0, ge=0)


class VehicleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    provider_id: str
    registration_no: str
    vehicle_type: str
    make_model: str
    capacity: int
    daily_rate: float
    status: str


class DriverCreate(BaseModel):
    provider_id: str
    full_name: str
    license_number: str
    phone: str
    languages: str = "English"


class DriverResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    provider_id: str
    full_name: str
    license_number: str
    phone: str
    languages: str
    rating: float
    status: str


class MaintenanceCreate(BaseModel):
    service_date: datetime
    service_type: str
    cost: float = Field(default=0.0, ge=0)
    notes: Optional[str] = None


class MaintenanceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    vehicle_id: str
    service_date: datetime
    service_type: str
    cost: float
    notes: Optional[str] = None


class TransferCreate(BaseModel):
    provider_id: str
    vehicle_id: Optional[str] = None
    driver_id: Optional[str] = None
    booking_id: Optional[str] = None
    service_type: str = "airport_transfer"
    pickup_location: str
    dropoff_location: str
    pickup_at: datetime
    passengers: int = Field(default=2, ge=1)
    price: float = Field(ge=0)
    is_sandbox: bool = False


class TransferResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    provider_id: str
    vehicle_id: Optional[str] = None
    driver_id: Optional[str] = None
    booking_id: Optional[str] = None
    service_type: str
    pickup_location: str
    dropoff_location: str
    pickup_at: datetime
    passengers: int
    price: float
    status: str
    is_sandbox: bool
