from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class TourGuideCreate(BaseModel):
    full_name: str
    languages: str = "English"
    specialty: str = "cultural"
    phone: Optional[str] = None


class TourGuideResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    organization_id: str
    full_name: str
    languages: str
    specialty: str
    phone: Optional[str] = None
    rating: float
    is_available: bool


class TourPackageCreate(BaseModel):
    destination_id: Optional[str] = None
    title: str
    code: str
    category: str = "family"
    scope: str = "international"
    duration_days: int = Field(default=5, ge=1)
    base_price: float = Field(gt=0)
    cost_per_guest: float = Field(default=0.0, ge=0)
    discount_percent: float = Field(default=0.0, ge=0, le=80)
    max_capacity: int = Field(default=20, ge=1)
    is_private: bool = False
    inclusions: list[str] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)
    description: str = ""
    image_url: Optional[str] = None
    is_sandbox: bool = False


class TourPackageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    organization_id: str
    destination_id: Optional[str] = None
    title: str
    code: str
    category: str
    scope: str
    duration_days: int
    base_price: float
    cost_per_guest: float
    discount_percent: float
    max_capacity: int
    is_private: bool
    inclusions: list[str]
    highlights: list[str]
    description: str
    image_url: Optional[str] = None
    rating: float
    is_active: bool
    is_sandbox: bool
    created_at: datetime


class TourScheduleCreate(BaseModel):
    guide_id: Optional[str] = None
    start_date: date
    end_date: date
    capacity: int = Field(default=20, ge=1)


class TourScheduleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    package_id: str
    guide_id: Optional[str] = None
    start_date: date
    end_date: date
    capacity: int
    booked_count: int
    status: str


class TourReviewCreate(BaseModel):
    reviewer_name: str
    rating: int = Field(ge=1, le=5)
    comment: str


class TourReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    package_id: str
    reviewer_name: str
    rating: int
    comment: str
    sentiment_label: Optional[str] = None
    created_at: datetime
