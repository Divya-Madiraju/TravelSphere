from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session
from app.api.v1.deps import check_resource_org, require_org_access, require_roles
from app.core.database import get_db
from app.core.exceptions import NotFoundError, ValidationDomainError
from app.models.auth import User
from app.models.supplier import Supplier, SupplierContract

router = APIRouter(prefix="/suppliers", tags=["Suppliers & Partners"])


class SupplierCreate(BaseModel):
    name: str
    supplier_type: str
    country: str
    contact_name: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    commission_rate: float = Field(default=10.0, ge=0, le=60)
    rating: float = Field(default=4.5, ge=1, le=5)
    reliability_score: float = Field(default=92.0, ge=0, le=100)


class SupplierResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    organization_id: str
    name: str
    supplier_type: str
    country: str
    contact_name: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    commission_rate: float
    rating: float
    reliability_score: float
    is_active: bool


class ContractCreate(BaseModel):
    supplier_id: str
    contract_code: str
    start_date: date
    end_date: date
    base_rate: float = Field(default=0.0, ge=0)
    commission_percent: float = Field(default=10.0, ge=0, le=60)
    payment_terms: str = "Net 30"
    terms_notes: Optional[str] = None


class ContractResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    supplier_id: str
    contract_code: str
    start_date: date
    end_date: date
    base_rate: float
    commission_percent: float
    payment_terms: str
    status: str


@router.get("", response_model=list[SupplierResponse])
def list_suppliers(
    supplier_type: Optional[str] = None,
    user: User = Depends(require_roles("org_admin", "agency_admin", "tour_operator", "finance_manager")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    q = db.query(Supplier).filter(Supplier.organization_id == org_id, Supplier.is_deleted.is_(False))
    if supplier_type:
        q = q.filter(Supplier.supplier_type == supplier_type)
    return q.order_by(Supplier.reliability_score.desc()).all()


@router.post("", response_model=SupplierResponse, status_code=status.HTTP_201_CREATED)
def create_supplier(
    payload: SupplierCreate,
    user: User = Depends(require_roles("org_admin", "agency_admin", "tour_operator")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    sup = Supplier(organization_id=org_id, **payload.model_dump())
    db.add(sup)
    db.commit()
    db.refresh(sup)
    return sup


@router.get("/contracts", response_model=list[ContractResponse])
def list_contracts(
    user: User = Depends(require_roles("org_admin", "agency_admin", "finance_manager")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    return db.query(SupplierContract).filter(SupplierContract.organization_id == org_id).order_by(SupplierContract.end_date.asc()).all()


@router.post("/contracts", response_model=ContractResponse, status_code=status.HTTP_201_CREATED)
def create_contract(
    payload: ContractCreate,
    user: User = Depends(require_roles("org_admin", "agency_admin")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    sup = db.query(Supplier).filter(Supplier.id == payload.supplier_id).first()
    if not sup:
        raise NotFoundError("Supplier", payload.supplier_id)
    check_resource_org(user, sup.organization_id)
    if payload.end_date < payload.start_date:
        raise ValidationDomainError("end_date must not precede start_date")
    contract = SupplierContract(organization_id=org_id, **payload.model_dump())
    db.add(contract)
    db.commit()
    db.refresh(contract)
    return contract


@router.get("/comparison")
def compare_suppliers(
    supplier_type: Optional[str] = None,
    user: User = Depends(require_roles("org_admin", "agency_admin", "finance_manager")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    q = db.query(Supplier).filter(Supplier.organization_id == org_id, Supplier.is_deleted.is_(False))
    if supplier_type:
        q = q.filter(Supplier.supplier_type == supplier_type)
    suppliers = q.all()
    ranked = sorted(
        suppliers,
        key=lambda s: (s.reliability_score * 0.5) + (s.rating * 10.0) + (s.commission_rate * 0.8),
        reverse=True,
    )
    return [
        {
            "id": s.id,
            "name": s.name,
            "supplier_type": s.supplier_type,
            "rating": s.rating,
            "reliability_score": s.reliability_score,
            "commission_rate": s.commission_rate,
            "composite_score": round((s.reliability_score * 0.5) + (s.rating * 10.0) + (s.commission_rate * 0.8), 2),
        }
        for s in ranked
    ]
