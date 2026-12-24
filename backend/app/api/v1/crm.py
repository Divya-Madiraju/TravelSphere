from datetime import date, datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.api.v1.deps import check_resource_org, get_current_user, require_org_access, require_roles
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.auth import User
from app.models.crm import (
    CommunicationRecord,
    Customer,
    LoyaltyAccount,
    LoyaltyTransaction,
    SupportTicket,
    TravelInquiry,
)

router = APIRouter(prefix="/crm", tags=["Travel CRM"])


class CustomerCreate(BaseModel):
    full_name: str
    email: EmailStr
    phone: Optional[str] = None
    country: Optional[str] = None
    segment: str = "leisure"
    preferred_categories: list[str] = Field(default_factory=list)
    preferred_budget_tier: str = "mid_range"
    notes: Optional[str] = None


class CustomerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    organization_id: str
    full_name: str
    email: str
    phone: Optional[str] = None
    country: Optional[str] = None
    segment: str
    preferred_categories: list[str]
    preferred_budget_tier: str
    total_bookings: int
    total_spend: float
    cancellation_count: int
    satisfaction_score: float
    last_booking_at: Optional[datetime] = None
    notes: Optional[str] = None


class CommCreate(BaseModel):
    channel: str = "email"
    direction: str = "outbound"
    subject: str
    summary: str


class CommResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    customer_id: str
    channel: str
    direction: str
    subject: str
    summary: str
    logged_by: Optional[str] = None
    created_at: datetime


class InquiryCreate(BaseModel):
    name: str
    email: EmailStr
    destination: str
    budget_estimate: float = Field(default=0.0, ge=0)
    travelers_count: int = Field(default=2, ge=1)
    follow_up_date: Optional[date] = None
    notes: Optional[str] = None


class InquiryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    email: str
    destination: str
    budget_estimate: float
    travelers_count: int
    status: str
    assigned_agent: Optional[str] = None
    follow_up_date: Optional[date] = None
    notes: Optional[str] = None


class LoyaltyAdjust(BaseModel):
    points_delta: int
    reason: str
    reference_id: Optional[str] = None


class LoyaltyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    customer_id: str
    tier: str
    points_balance: int
    lifetime_points: int


class TicketCreate(BaseModel):
    ticket_type: str = "inquiry"
    subject: str
    description: str
    priority: str = "medium"
    customer_id: Optional[str] = None


class TicketUpdate(BaseModel):
    status: Optional[str] = None
    assigned_to: Optional[str] = None
    resolution_notes: Optional[str] = None
    is_escalated: Optional[bool] = None


class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    ticket_type: str
    subject: str
    description: str
    priority: str
    status: str
    assigned_to: Optional[str] = None
    resolution_notes: Optional[str] = None
    is_escalated: bool
    created_at: datetime


def _compute_tier(lifetime: int) -> str:
    if lifetime >= 25000:
        return "diamond"
    if lifetime >= 10000:
        return "platinum"
    if lifetime >= 3000:
        return "gold"
    return "silver"


@router.get("/customers", response_model=list[CustomerResponse])
def list_customers(
    q: Optional[str] = None,
    segment: Optional[str] = None,
    user: User = Depends(require_roles("org_admin", "agency_admin", "agent")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    query = db.query(Customer).filter(Customer.organization_id == org_id, Customer.is_deleted.is_(False))
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(or_(Customer.full_name.ilike(like), Customer.email.ilike(like)))
    if segment:
        query = query.filter(Customer.segment == segment)
    return query.order_by(Customer.total_spend.desc()).all()


@router.post("/customers", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreate,
    user: User = Depends(require_roles("org_admin", "agency_admin", "agent")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    cust = Customer(organization_id=org_id, **payload.model_dump())
    db.add(cust)
    db.flush()
    db.add(LoyaltyAccount(organization_id=org_id, customer_id=cust.id, tier="silver"))
    db.commit()
    db.refresh(cust)
    return cust


@router.post("/customers/{customer_id}/communications", response_model=CommResponse, status_code=status.HTTP_201_CREATED)
def log_communication(
    customer_id: str,
    payload: CommCreate,
    user: User = Depends(require_roles("org_admin", "agency_admin", "agent")),
    db: Session = Depends(get_db),
):
    cust = db.query(Customer).filter(Customer.id == customer_id).first()
    if not cust:
        raise NotFoundError("Customer", customer_id)
    check_resource_org(user, cust.organization_id)
    rec = CommunicationRecord(organization_id=cust.organization_id, customer_id=cust.id, logged_by=user.full_name, **payload.model_dump())
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.get("/customers/{customer_id}/communications", response_model=list[CommResponse])
def list_communications(
    customer_id: str,
    user: User = Depends(require_roles("org_admin", "agency_admin", "agent")),
    db: Session = Depends(get_db),
):
    cust = db.query(Customer).filter(Customer.id == customer_id).first()
    if not cust:
        raise NotFoundError("Customer", customer_id)
    check_resource_org(user, cust.organization_id)
    return db.query(CommunicationRecord).filter(CommunicationRecord.customer_id == customer_id).order_by(CommunicationRecord.created_at.desc()).all()


@router.get("/customers/{customer_id}/loyalty", response_model=LoyaltyResponse)
def get_loyalty(
    customer_id: str,
    user: User = Depends(require_roles("org_admin", "agency_admin", "agent")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    acct = db.query(LoyaltyAccount).filter(LoyaltyAccount.customer_id == customer_id, LoyaltyAccount.organization_id == org_id).first()
    if not acct:
        raise NotFoundError("LoyaltyAccount", customer_id)
    return acct


@router.post("/customers/{customer_id}/loyalty/adjust", response_model=LoyaltyResponse)
def adjust_loyalty(
    customer_id: str,
    payload: LoyaltyAdjust,
    user: User = Depends(require_roles("org_admin", "agency_admin", "agent")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    acct = db.query(LoyaltyAccount).filter(LoyaltyAccount.customer_id == customer_id, LoyaltyAccount.organization_id == org_id).first()
    if not acct:
        raise NotFoundError("LoyaltyAccount", customer_id)
    acct.points_balance = max(0, acct.points_balance + payload.points_delta)
    if payload.points_delta > 0:
        acct.lifetime_points += payload.points_delta
    acct.tier = _compute_tier(acct.lifetime_points)
    db.add(LoyaltyTransaction(account_id=acct.id, **payload.model_dump()))
    db.commit()
    db.refresh(acct)
    return acct


@router.get("/inquiries", response_model=list[InquiryResponse])
def list_inquiries(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    user: User = Depends(require_roles("org_admin", "agency_admin", "agent")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    q = db.query(TravelInquiry).filter(TravelInquiry.organization_id == org_id)
    if status_filter:
        q = q.filter(TravelInquiry.status == status_filter)
    return q.order_by(TravelInquiry.created_at.desc()).all()


@router.post("/inquiries", response_model=InquiryResponse, status_code=status.HTTP_201_CREATED)
def create_inquiry(
    payload: InquiryCreate,
    user: User = Depends(require_roles("org_admin", "agency_admin", "agent")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    inq = TravelInquiry(organization_id=org_id, assigned_agent=user.full_name, **payload.model_dump())
    db.add(inq)
    db.commit()
    db.refresh(inq)
    return inq


@router.get("/tickets", response_model=list[TicketResponse])
def list_tickets(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(SupportTicket)
    if set(user.role_names) == {"traveller"} or not user.organization_id:
        q = q.filter(SupportTicket.user_id == user.id)
    elif "super_admin" not in user.role_names:
        q = q.filter(SupportTicket.organization_id == user.organization_id)
    return q.order_by(SupportTicket.created_at.desc()).all()


@router.post("/tickets", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
def create_ticket(payload: TicketCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ticket = SupportTicket(organization_id=user.organization_id, user_id=user.id, **payload.model_dump())
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


@router.patch("/tickets/{ticket_id}", response_model=TicketResponse)
def update_ticket(
    ticket_id: str,
    payload: TicketUpdate,
    user: User = Depends(require_roles("org_admin", "agency_admin", "agent")),
    db: Session = Depends(get_db),
):
    ticket = db.query(SupportTicket).filter(SupportTicket.id == ticket_id).first()
    if not ticket:
        raise NotFoundError("SupportTicket", ticket_id)
    if ticket.organization_id:
        check_resource_org(user, ticket.organization_id)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(ticket, k, v)
    db.commit()
    db.refresh(ticket)
    return ticket
