from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class HotelCreate(BaseModel):
    destination_id: Optional[str] = None
    name: str
    city: str
    country: str
    address: str = ""
    star_rating: int = Field(default=4, ge=1, le=5)
    description: str = ""
    amenities: list[str] = Field(default_factory=list)
    images: list[str] = Field(default_factory=list)
    cancellation_policy: str = "Free cancellation up to 48 hours before check-in"
    check_in_time: str = "15:00"
    check_out_time: str = "11:00"
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    is_sandbox: bool = False


class HotelResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    organization_id: str
    destination_id: Optional[str] = None
    name: str
    city: str
    country: str
    address: str
    star_rating: int
    guest_rating: float
    description: str
    amenities: list[str]
    images: list[str]
    cancellation_policy: str
    check_in_time: str
    check_out_time: str
    is_active: bool
    is_sandbox: bool
    created_at: datetime


class RoomCategoryCreate(BaseModel):
    name: str
    base_price: float = Field(gt=0)
    max_occupancy: int = Field(default=2, ge=1, le=12)
    bed_type: str = "Queen"
    size_sqm: Optional[float] = None
    amenities: list[str] = Field(default_factory=list)


class RoomCategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    hotel_id: str
    name: str
    base_price: float
    max_occupancy: int
    bed_type: str
    size_sqm: Optional[float] = None
    amenities: list[str]


class HotelRoomCreate(BaseModel):
    category_id: str
    room_number: str
    floor: int = Field(default=1, ge=0)


class HotelRoomResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    hotel_id: str
    category_id: str
    room_number: str
    floor: int
    housekeeping_status: str
    occupancy_status: str
    is_active: bool


class RoomStatusUpdate(BaseModel):
    housekeeping_status: Optional[str] = None
    occupancy_status: Optional[str] = None


class SeasonalRateCreate(BaseModel):
    category_id: Optional[str] = None
    name: str
    start_date: date
    end_date: date
    multiplier: float = Field(gt=0.2, le=5.0)


class SeasonalRateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    hotel_id: str
    category_id: Optional[str] = None
    name: str
    start_date: date
    end_date: date
    multiplier: float
    is_active: bool


class HotelReviewCreate(BaseModel):
    guest_name: str
    rating: int = Field(ge=1, le=5)
    title: Optional[str] = None
    comment: str


class HotelReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    hotel_id: str
    guest_name: str
    rating: int
    title: Optional[str] = None
    comment: str
    sentiment_label: Optional[str] = None
    created_at: datetime


class HousekeepingTaskCreate(BaseModel):
    room_id: str
    assigned_to: Optional[str] = None
    task_type: str = "turnover"
    notes: Optional[str] = None


class HousekeepingTaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    hotel_id: str
    room_id: str
    assigned_to: Optional[str] = None
    task_type: str
    status: str
    notes: Optional[str] = None
    created_at: datetime
