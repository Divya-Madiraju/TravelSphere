from datetime import date, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session
from app.api.v1.deps import get_current_user, require_roles
from app.core.database import get_db
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.auth import User
from app.models.document import InsuranceRecord, TravelDocument, VisaApplication

router = APIRouter(prefix="/documents", tags=["Travel Documents & Compliance"])


def _mask_number(num: str) -> str:
    clean = num.strip()
    if len(clean) <= 4:
        return "****"
    return "*" * (len(clean) - 4) + clean[-4:]


class DocumentCreate(BaseModel):
    document_type: str
    document_number: str = ""
    issuing_country: Optional[str] = None
    expiry_date: Optional[date] = None
    booking_id: Optional[str] = None
    notes: Optional[str] = None


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    user_id: str
    booking_id: Optional[str] = None
    document_type: str
    document_number_masked: str
    issuing_country: Optional[str] = None
    expiry_date: Optional[date] = None
    status: str
    notes: Optional[str] = None


class VisaCreate(BaseModel):
    applicant_name: str
    destination_country: str
    visa_type: str = "tourist"
    intended_travel_date: Optional[date] = None
    service_fee: float = Field(default=0.0, ge=0)
    notes: Optional[str] = None


class VisaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    applicant_name: str
    destination_country: str
    visa_type: str
    intended_travel_date: Optional[date] = None
    status: str
    service_fee: float
    notes: Optional[str] = None


class InsuranceCreate(BaseModel):
    provider_name: str
    policy_reference: str
    coverage_type: str = "comprehensive"
    coverage_amount: float = Field(default=50000.0, gt=0)
    premium_amount: float = Field(default=0.0, ge=0)
    valid_from: date
    valid_until: date
    booking_id: Optional[str] = None


class InsuranceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    provider_name: str
    policy_reference: str
    coverage_type: str
    coverage_amount: float
    premium_amount: float
    valid_from: date
    valid_until: date
    status: str


@router.get("", response_model=list[DocumentResponse])
def list_documents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(TravelDocument).filter(TravelDocument.is_deleted.is_(False))
    if "super_admin" not in user.role_names and not set(user.role_names).intersection({"org_admin", "agency_admin"}):
        q = q.filter(TravelDocument.user_id == user.id)
    elif user.organization_id and "super_admin" not in user.role_names:
        q = q.filter((TravelDocument.organization_id == user.organization_id) | (TravelDocument.user_id == user.id))
    return q.order_by(TravelDocument.expiry_date.asc()).all()


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
def add_document(payload: DocumentCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = TravelDocument(
        organization_id=user.organization_id,
        user_id=user.id,
        booking_id=payload.booking_id,
        document_type=payload.document_type,
        document_number_masked=_mask_number(payload.document_number),
        issuing_country=payload.issuing_country,
        expiry_date=payload.expiry_date,
        status="expired" if (payload.expiry_date and payload.expiry_date < date.today()) else "valid",
        notes=payload.notes,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


@router.get("/expiring-soon", response_model=list[DocumentResponse])
def expiring_soon(
    days: int = Query(default=180, ge=7, le=730),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cutoff = date.today() + timedelta(days=days)
    q = db.query(TravelDocument).filter(
        TravelDocument.is_deleted.is_(False),
        TravelDocument.expiry_date.is_not(None),
        TravelDocument.expiry_date <= cutoff,
    )
    if "super_admin" not in user.role_names and not set(user.role_names).intersection({"org_admin", "agency_admin"}):
        q = q.filter(TravelDocument.user_id == user.id)
    elif user.organization_id and "super_admin" not in user.role_names:
        q = q.filter(TravelDocument.organization_id == user.organization_id)
    return q.order_by(TravelDocument.expiry_date.asc()).all()


@router.get("/visas", response_model=list[VisaResponse])
def list_visas(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(VisaApplication)
    if "super_admin" not in user.role_names and not set(user.role_names).intersection({"org_admin", "agency_admin", "agent"}):
        q = q.filter(VisaApplication.user_id == user.id)
    elif user.organization_id and "super_admin" not in user.role_names:
        q = q.filter(VisaApplication.organization_id == user.organization_id)
    return q.order_by(VisaApplication.created_at.desc()).all()


@router.post("/visas", response_model=VisaResponse, status_code=status.HTTP_201_CREATED)
def create_visa_request(payload: VisaCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    app_rec = VisaApplication(organization_id=user.organization_id, user_id=user.id, **payload.model_dump())
    db.add(app_rec)
    db.commit()
    db.refresh(app_rec)
    return app_rec


@router.patch("/visas/{visa_id}/status", response_model=VisaResponse)
def update_visa_status(
    visa_id: str,
    new_status: str,
    user: User = Depends(require_roles("org_admin", "agency_admin", "agent")),
    db: Session = Depends(get_db),
):
    rec = db.query(VisaApplication).filter(VisaApplication.id == visa_id).first()
    if not rec:
        raise NotFoundError("VisaApplication", visa_id)
    if rec.organization_id != user.organization_id and "super_admin" not in user.role_names:
        raise ForbiddenError("Cross-tenant access denied")
    rec.status = new_status
    db.commit()
    db.refresh(rec)
    return rec


@router.get("/insurance", response_model=list[InsuranceResponse])
def list_insurance(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(InsuranceRecord)
    if "super_admin" not in user.role_names and not set(user.role_names).intersection({"org_admin", "agency_admin"}):
        q = q.filter(InsuranceRecord.user_id == user.id)
    elif user.organization_id and "super_admin" not in user.role_names:
        q = q.filter(InsuranceRecord.organization_id == user.organization_id)
    return q.order_by(InsuranceRecord.valid_until.asc()).all()


@router.post("/insurance", response_model=InsuranceResponse, status_code=status.HTTP_201_CREATED)
def add_insurance(payload: InsuranceCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rec = InsuranceRecord(organization_id=user.organization_id, user_id=user.id, **payload.model_dump())
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec
