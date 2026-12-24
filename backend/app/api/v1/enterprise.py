from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session
from app.api.v1.deps import check_resource_org, get_current_user, require_org_access, require_roles
from app.core.database import get_db
from app.core.exceptions import NotFoundError, ValidationDomainError
from app.models.auth import User
from app.models.enterprise import (
    AffiliatePartner,
    ApprovalRequest,
    BudgetPlan,
    ComplianceRecord,
    CorporateAccount,
    Franchise,
    GroupTrip,
    KnowledgeArticle,
    MarketingCampaign,
    TourismEvent,
    TravelVoucher,
)

router = APIRouter(prefix="/enterprise", tags=["Enterprise Operations"])


class CorporateCreate(BaseModel):
    company_name: str
    account_code: str
    annual_budget: float = Field(default=100000.0, gt=0)
    policy_max_hotel_nightly: float = Field(default=350.0, gt=0)
    policy_max_flight_fare: float = Field(default=1200.0, gt=0)
    requires_approval_above: float = Field(default=1500.0, ge=0)
    contact_email: Optional[str] = None


class ApprovalCreate(BaseModel):
    corporate_account_id: Optional[str] = None
    requester_name: str
    request_type: str = "booking"
    reference_id: Optional[str] = None
    amount: float = Field(ge=0)
    reason: str = ""


class GroupTripCreate(BaseModel):
    name: str
    organizer_name: str
    destination: str
    start_date: date
    end_date: date
    headcount: int = Field(default=10, ge=2)
    group_discount_pct: float = Field(default=10.0, ge=0, le=50)
    estimated_total: float = Field(default=0.0, ge=0)


class CampaignCreate(BaseModel):
    name: str
    channel: str = "email"
    target_segment: str = "all"
    budget: float = Field(default=0.0, ge=0)


class AffiliateCreate(BaseModel):
    name: str
    code: str
    commission_percent: float = Field(default=8.0, ge=0, le=40)


class VoucherCreate(BaseModel):
    code: str
    voucher_type: str = "discount"
    discount_value: float = Field(gt=0)
    is_percent: bool = False
    min_booking_amount: float = Field(default=0.0, ge=0)
    max_redemptions: int = Field(default=100, ge=1)
    expires_on: Optional[date] = None


class EventCreate(BaseModel):
    name: str
    city: str
    category: str = "festival"
    event_date: date
    expected_attendance: int = Field(default=500, ge=1)
    ticket_price: float = Field(default=0.0, ge=0)


class ArticleCreate(BaseModel):
    title: str
    category: str = "general"
    content: str
    tags: list[str] = Field(default_factory=list)


class ComplianceCreate(BaseModel):
    title: str
    framework: str = "GDPR"
    owner: str = "Compliance Team"
    due_date: Optional[date] = None
    status: str = "compliant"
    notes: Optional[str] = None


class BudgetCreate(BaseModel):
    name: str
    fiscal_year: int
    department: str = "Operations"
    allocated_amount: float = Field(gt=0)
    actual_amount: float = Field(default=0.0, ge=0)
    notes: Optional[str] = None


class FranchiseCreate(BaseModel):
    name: str
    region: str
    owner_name: str
    royalty_percent: float = Field(default=7.0, ge=0, le=30)
    revenue_ytd: float = Field(default=0.0, ge=0)


@router.get("/corporate")
def list_corporate(user: User = Depends(require_roles("org_admin", "corporate_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    rows = db.query(CorporateAccount).filter(CorporateAccount.organization_id == org_id, CorporateAccount.is_deleted.is_(False)).all()
    return [
        {
            "id": r.id, "company_name": r.company_name, "account_code": r.account_code,
            "annual_budget": r.annual_budget, "spent_amount": r.spent_amount,
            "policy_max_hotel_nightly": r.policy_max_hotel_nightly, "policy_max_flight_fare": r.policy_max_flight_fare,
            "requires_approval_above": r.requires_approval_above, "is_active": r.is_active,
        }
        for r in rows
    ]


@router.post("/corporate", status_code=status.HTTP_201_CREATED)
def create_corporate(payload: CorporateCreate, user: User = Depends(require_roles("org_admin", "corporate_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    acct = CorporateAccount(organization_id=org_id, **payload.model_dump())
    db.add(acct)
    db.commit()
    db.refresh(acct)
    return {"id": acct.id, "company_name": acct.company_name, "account_code": acct.account_code, "annual_budget": acct.annual_budget}


@router.post("/corporate/{account_id}/check-policy")
def check_corporate_policy(
    account_id: str,
    hotel_nightly: float = Query(default=0.0, ge=0),
    flight_fare: float = Query(default=0.0, ge=0),
    total_amount: float = Query(default=0.0, ge=0),
    user: User = Depends(require_roles("org_admin", "corporate_admin", "agent")),
    db: Session = Depends(get_db),
):
    acct = db.query(CorporateAccount).filter(CorporateAccount.id == account_id).first()
    if not acct:
        raise NotFoundError("CorporateAccount", account_id)
    check_resource_org(user, acct.organization_id)
    violations = []
    if hotel_nightly > acct.policy_max_hotel_nightly:
        violations.append(f"Hotel rate ${hotel_nightly} exceeds cap ${acct.policy_max_hotel_nightly}")
    if flight_fare > acct.policy_max_flight_fare:
        violations.append(f"Flight fare ${flight_fare} exceeds cap ${acct.policy_max_flight_fare}")
    needs_approval = total_amount > acct.requires_approval_above or len(violations) > 0
    return {"compliant": len(violations) == 0, "requires_approval": needs_approval, "violations": violations}


@router.get("/approvals")
def list_approvals(user: User = Depends(require_roles("org_admin", "corporate_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    rows = db.query(ApprovalRequest).filter(ApprovalRequest.organization_id == org_id).order_by(ApprovalRequest.created_at.desc()).all()
    return [{"id": r.id, "requester_name": r.requester_name, "request_type": r.request_type, "amount": r.amount, "reason": r.reason, "status": r.status, "decided_by": r.decided_by} for r in rows]


@router.post("/approvals", status_code=status.HTTP_201_CREATED)
def create_approval(payload: ApprovalCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    rec = ApprovalRequest(organization_id=org_id, **payload.model_dump())
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "status": rec.status, "amount": rec.amount}


@router.patch("/approvals/{approval_id}")
def decide_approval(approval_id: str, decision: str = Query(pattern="^(approved|rejected)$"), user: User = Depends(require_roles("org_admin", "corporate_admin")), db: Session = Depends(get_db)):
    rec = db.query(ApprovalRequest).filter(ApprovalRequest.id == approval_id).first()
    if not rec:
        raise NotFoundError("ApprovalRequest", approval_id)
    check_resource_org(user, rec.organization_id)
    rec.status = decision
    rec.decided_by = user.full_name
    db.commit()
    return {"id": rec.id, "status": rec.status, "decided_by": rec.decided_by}


@router.get("/groups")
def list_groups(user: User = Depends(require_roles("org_admin", "agency_admin", "corporate_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    rows = db.query(GroupTrip).filter(GroupTrip.organization_id == org_id).all()
    return [{"id": r.id, "name": r.name, "destination": r.destination, "headcount": r.headcount, "group_discount_pct": r.group_discount_pct, "estimated_total": r.estimated_total, "status": r.status, "start_date": str(r.start_date), "end_date": str(r.end_date)} for r in rows]


@router.post("/groups", status_code=status.HTTP_201_CREATED)
def create_group(payload: GroupTripCreate, user: User = Depends(require_roles("org_admin", "agency_admin", "corporate_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    rec = GroupTrip(organization_id=org_id, **payload.model_dump())
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "name": rec.name, "status": rec.status}


@router.get("/campaigns")
def list_campaigns(user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    rows = db.query(MarketingCampaign).filter(MarketingCampaign.organization_id == org_id).all()
    return [{"id": r.id, "name": r.name, "channel": r.channel, "target_segment": r.target_segment, "budget": r.budget, "conversions": r.conversions, "revenue_attributed": r.revenue_attributed, "status": r.status} for r in rows]


@router.post("/campaigns", status_code=status.HTTP_201_CREATED)
def create_campaign(payload: CampaignCreate, user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    c = MarketingCampaign(organization_id=org_id, **payload.model_dump())
    db.add(c)
    db.commit()
    db.refresh(c)
    return {"id": c.id, "name": c.name, "status": c.status}


@router.get("/affiliates")
def list_affiliates(user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    rows = db.query(AffiliatePartner).filter(AffiliatePartner.organization_id == org_id).all()
    return [{"id": r.id, "name": r.name, "code": r.code, "commission_percent": r.commission_percent, "referrals_count": r.referrals_count, "total_commission_earned": r.total_commission_earned} for r in rows]


@router.post("/affiliates", status_code=status.HTTP_201_CREATED)
def create_affiliate(payload: AffiliateCreate, user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    a = AffiliatePartner(organization_id=org_id, **payload.model_dump())
    db.add(a)
    db.commit()
    db.refresh(a)
    return {"id": a.id, "name": a.name, "code": a.code}


@router.get("/vouchers")
def list_vouchers(user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    rows = db.query(TravelVoucher).filter(TravelVoucher.organization_id == org_id).all()
    return [{"id": r.id, "code": r.code, "voucher_type": r.voucher_type, "discount_value": r.discount_value, "is_percent": r.is_percent, "times_redeemed": r.times_redeemed, "max_redemptions": r.max_redemptions, "is_active": r.is_active} for r in rows]


@router.post("/vouchers", status_code=status.HTTP_201_CREATED)
def create_voucher(payload: VoucherCreate, user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    v = TravelVoucher(organization_id=org_id, **{**payload.model_dump(), "code": payload.code.upper()})
    db.add(v)
    db.commit()
    db.refresh(v)
    return {"id": v.id, "code": v.code, "discount_value": v.discount_value}


@router.post("/vouchers/{code}/validate")
def validate_voucher(code: str, booking_amount: float = Query(gt=0), db: Session = Depends(get_db)):
    v = db.query(TravelVoucher).filter(TravelVoucher.code == code.upper(), TravelVoucher.is_active.is_(True)).first()
    if not v:
        raise NotFoundError("Voucher", code)
    if v.expires_on and v.expires_on < date.today():
        raise ValidationDomainError("Voucher has expired")
    if v.times_redeemed >= v.max_redemptions:
        raise ValidationDomainError("Voucher redemption limit reached")
    if booking_amount < v.min_booking_amount:
        raise ValidationDomainError(f"Minimum booking amount is ${v.min_booking_amount}")
    discount = round(booking_amount * (v.discount_value / 100.0), 2) if v.is_percent else round(min(v.discount_value, booking_amount), 2)
    return {"valid": True, "code": v.code, "discount_amount": discount, "final_amount": round(booking_amount - discount, 2)}


@router.get("/events")
def list_events(db: Session = Depends(get_db)):
    rows = db.query(TourismEvent).order_by(TourismEvent.event_date.asc()).all()
    return [{"id": r.id, "name": r.name, "city": r.city, "category": r.category, "event_date": str(r.event_date), "expected_attendance": r.expected_attendance, "ticket_price": r.ticket_price, "status": r.status} for r in rows]


@router.post("/events", status_code=status.HTTP_201_CREATED)
def create_event(payload: EventCreate, user: User = Depends(require_roles("org_admin", "tour_operator")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    e = TourismEvent(organization_id=org_id, **payload.model_dump())
    db.add(e)
    db.commit()
    db.refresh(e)
    return {"id": e.id, "name": e.name}


@router.get("/knowledge")
def list_articles(q: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(KnowledgeArticle).filter(KnowledgeArticle.is_published.is_(True))
    if q:
        like = f"%{q.strip()}%"
        query = query.filter((KnowledgeArticle.title.ilike(like)) | (KnowledgeArticle.content.ilike(like)))
    rows = query.order_by(KnowledgeArticle.created_at.desc()).all()
    return [{"id": r.id, "title": r.title, "category": r.category, "content": r.content, "tags": r.tags} for r in rows]


@router.post("/knowledge", status_code=status.HTTP_201_CREATED)
def create_article(payload: ArticleCreate, user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    a = KnowledgeArticle(organization_id=user.organization_id, **payload.model_dump())
    db.add(a)
    db.commit()
    db.refresh(a)
    return {"id": a.id, "title": a.title}


@router.get("/compliance")
def list_compliance(user: User = Depends(require_roles("org_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    rows = db.query(ComplianceRecord).filter(ComplianceRecord.organization_id == org_id).all()
    return [{"id": r.id, "title": r.title, "framework": r.framework, "owner": r.owner, "status": r.status, "due_date": str(r.due_date) if r.due_date else None} for r in rows]


@router.post("/compliance", status_code=status.HTTP_201_CREATED)
def create_compliance(payload: ComplianceCreate, user: User = Depends(require_roles("org_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    c = ComplianceRecord(organization_id=org_id, **payload.model_dump())
    db.add(c)
    db.commit()
    db.refresh(c)
    return {"id": c.id, "title": c.title, "status": c.status}


@router.get("/budgets")
def list_budgets(user: User = Depends(require_roles("org_admin", "finance_manager")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    rows = db.query(BudgetPlan).filter(BudgetPlan.organization_id == org_id).all()
    return [{"id": r.id, "name": r.name, "fiscal_year": r.fiscal_year, "department": r.department, "allocated_amount": r.allocated_amount, "actual_amount": r.actual_amount, "utilization_pct": round((r.actual_amount / r.allocated_amount) * 100, 1) if r.allocated_amount else 0.0} for r in rows]


@router.post("/budgets", status_code=status.HTTP_201_CREATED)
def create_budget(payload: BudgetCreate, user: User = Depends(require_roles("org_admin", "finance_manager")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    b = BudgetPlan(organization_id=org_id, **payload.model_dump())
    db.add(b)
    db.commit()
    db.refresh(b)
    return {"id": b.id, "name": b.name}


@router.get("/franchises")
def list_franchises(user: User = Depends(require_roles("org_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    rows = db.query(Franchise).filter(Franchise.organization_id == org_id).all()
    return [{"id": r.id, "name": r.name, "region": r.region, "owner_name": r.owner_name, "royalty_percent": r.royalty_percent, "revenue_ytd": r.revenue_ytd, "is_active": r.is_active} for r in rows]


@router.post("/franchises", status_code=status.HTTP_201_CREATED)
def create_franchise(payload: FranchiseCreate, user: User = Depends(require_roles("org_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    f = Franchise(organization_id=org_id, **payload.model_dump())
    db.add(f)
    db.commit()
    db.refresh(f)
    return {"id": f.id, "name": f.name}
