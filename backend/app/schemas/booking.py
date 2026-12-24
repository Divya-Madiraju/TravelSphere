from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class BookingItemCreate(BaseModel):
    service_type: str
    service_id: str
    title: str
    quantity: int = Field(default=1, ge=1)
    unit_price: float = Field(ge=0)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    details: dict = Field(default_factory=dict)
    is_sandbox: bool = False


class BookingItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    service_type: str
    service_id: str
    title: str
    quantity: int
    unit_price: float
    total_price: float
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    details: dict
    is_sandbox: bool


class BookingPassengerCreate(BaseModel):
    full_name: str
    passenger_type: str = "adult"
    email: Optional[str] = None
    phone: Optional[str] = None
    nationality: Optional[str] = None
    seat_preference: Optional[str] = None
    meal_preference: Optional[str] = None


class BookingPassengerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    full_name: str
    passenger_type: str
    email: Optional[str] = None
    phone: Optional[str] = None
    nationality: Optional[str] = None
    seat_preference: Optional[str] = None
    meal_preference: Optional[str] = None


class BookingCreate(BaseModel):
    booking_type: str = "individual"
    currency: str = "USD"
    items: list[BookingItemCreate]
    passengers: list[BookingPassengerCreate] = Field(default_factory=list)
    discount_amount: float = Field(default=0.0, ge=0)
    travel_start_date: Optional[date] = None
    travel_end_date: Optional[date] = None
    notes: Optional[str] = None
    idempotency_key: Optional[str] = None
    cancellation_policy_id: Optional[str] = None
    customer_id: Optional[str] = None
    corporate_account_id: Optional[str] = None
    branch_id: Optional[str] = None
    is_sandbox: bool = False


class BookingModifyRequest(BaseModel):
    travel_start_date: Optional[date] = None
    travel_end_date: Optional[date] = None
    notes: Optional[str] = None
    passengers: Optional[list[BookingPassengerCreate]] = None


class BookingStatusRequest(BaseModel):
    reason: str = ""


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    organization_id: str
    user_id: Optional[str] = None
    customer_id: Optional[str] = None
    reference_code: str
    booking_type: str
    status: str
    currency: str
    subtotal: float
    tax_amount: float
    discount_amount: float
    total_amount: float
    paid_amount: float
    cancellation_fee: float
    refunded_amount: float
    travel_start_date: Optional[date] = None
    travel_end_date: Optional[date] = None
    notes: Optional[str] = None
    is_sandbox: bool
    items: list[BookingItemResponse] = Field(default_factory=list)
    passengers: list[BookingPassengerResponse] = Field(default_factory=list)
    created_at: datetime


class CancellationPolicyCreate(BaseModel):
    name: str
    free_cancel_hours: int = Field(default=48, ge=0)
    penalty_percent_before: float = Field(default=0.0, ge=0, le=100)
    penalty_percent_after: float = Field(default=25.0, ge=0, le=100)
    no_show_penalty_percent: float = Field(default=100.0, ge=0, le=100)
    description: Optional[str] = None


class CancellationPolicyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    organization_id: str
    name: str
    free_cancel_hours: int
    penalty_percent_before: float
    penalty_percent_after: float
    no_show_penalty_percent: float
    description: Optional[str] = None
