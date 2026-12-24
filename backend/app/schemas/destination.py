from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class CountryCreate(BaseModel):
    name: str
    iso_code: str = Field(min_length=2, max_length=3)
    region: str
    currency: str = "USD"
    language: Optional[str] = None


class CountryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    iso_code: str
    region: str
    currency: str
    language: Optional[str] = None


class DestinationCreate(BaseModel):
    name: str
    country_name: str
    city_name: str
    category: str = "leisure"
    best_season: str = "year_round"
    description: str = ""
    cultural_notes: Optional[str] = None
    average_daily_budget: float = Field(default=150.0, gt=0)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    image_url: Optional[str] = None
    is_featured: bool = False
    is_sandbox: bool = False


class DestinationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    country_name: str
    city_name: str
    category: str
    best_season: str
    description: str
    cultural_notes: Optional[str] = None
    average_daily_budget: float
    rating: float
    popularity_score: float
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    image_url: Optional[str] = None
    is_featured: bool
    is_sandbox: bool
    created_at: datetime


class AttractionCreate(BaseModel):
    name: str
    category: str = "landmark"
    description: Optional[str] = None
    entry_fee: float = Field(default=0.0, ge=0)
    duration_hours: float = Field(default=2.0, gt=0)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    is_sandbox: bool = False


class AttractionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    destination_id: str
    name: str
    category: str
    description: Optional[str] = None
    entry_fee: float
    duration_hours: float
    rating: float
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    is_sandbox: bool


class DestinationReviewCreate(BaseModel):
    reviewer_name: str
    rating: int = Field(ge=1, le=5)
    title: Optional[str] = None
    comment: str = Field(min_length=3)


class DestinationReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    destination_id: str
    reviewer_name: str
    rating: int
    title: Optional[str] = None
    comment: str
    moderation_status: str
    created_at: datetime
