from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    slug: str = Field(min_length=2, max_length=100)
    org_type: str = "agency"
    country: str = "Global"
    currency: str = "USD"
    timezone: str = "UTC"
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None


class OrganizationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    slug: str
    org_type: str
    country: str
    currency: str
    timezone: str
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    is_active: bool
    subscription_tier: str
    created_at: datetime


class AgencyCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    code: str = Field(min_length=2, max_length=32)
    license_number: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    commission_rate: float = Field(default=10.0, ge=0, le=60)
    description: Optional[str] = None


class AgencyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    organization_id: str
    name: str
    code: str
    license_number: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    commission_rate: float
    is_active: bool
    description: Optional[str] = None
    created_at: datetime


class BranchCreate(BaseModel):
    agency_id: str
    name: str = Field(min_length=2, max_length=160)
    code: str = Field(min_length=2, max_length=32)
    city: str
    country: str
    address: Optional[str] = None
    manager_name: Optional[str] = None
    phone: Optional[str] = None
    is_headquarters: bool = False


class BranchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    organization_id: str
    agency_id: str
    name: str
    code: str
    city: str
    country: str
    address: Optional[str] = None
    manager_name: Optional[str] = None
    phone: Optional[str] = None
    is_headquarters: bool
    is_active: bool
    created_at: datetime


class OrgSettingUpsert(BaseModel):
    key: str = Field(min_length=2, max_length=100)
    value: dict
    description: Optional[str] = None


class OrgSettingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    organization_id: str
    key: str
    value: dict
    description: Optional[str] = None
