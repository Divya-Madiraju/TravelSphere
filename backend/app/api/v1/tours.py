from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session
from app.api.v1.deps import check_resource_org, require_org_access, require_roles
from app.core.database import get_db
from app.core.exceptions import NotFoundError, ValidationDomainError
from app.models.auth import User
from app.models.tour import TourGuide, TourPackage, TourReview, TourSchedule
from app.schemas.tour import (
    TourGuideCreate,
    TourGuideResponse,
    TourPackageCreate,
    TourPackageResponse,
    TourReviewCreate,
    TourReviewResponse,
    TourScheduleCreate,
    TourScheduleResponse,
)

router = APIRouter(prefix="/tours", tags=["Tours & Packages"])


@router.get("", response_model=list[TourPackageResponse])
def list_tours(
    q: Optional[str] = None,
    category: Optional[str] = None,
    scope: Optional[str] = None,
    max_price: Optional[float] = None,
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    query = db.query(TourPackage).filter(TourPackage.is_deleted.is_(False), TourPackage.is_active.is_(True))
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(or_(TourPackage.title.ilike(like), TourPackage.description.ilike(like)))
    if category:
        query = query.filter(TourPackage.category == category)
    if scope:
        query = query.filter(TourPackage.scope == scope)
    if max_price is not None:
        query = query.filter(TourPackage.base_price <= max_price)
    return query.order_by(TourPackage.rating.desc()).limit(limit).all()


@router.post("", response_model=TourPackageResponse, status_code=status.HTTP_201_CREATED)
def create_tour(
    payload: TourPackageCreate,
    user: User = Depends(require_roles("org_admin", "tour_operator", "agency_admin")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    pkg = TourPackage(organization_id=org_id, **payload.model_dump())
    db.add(pkg)
    db.commit()
    db.refresh(pkg)
    return pkg


@router.get("/guides", response_model=list[TourGuideResponse])
def list_guides(
    user: User = Depends(require_roles("org_admin", "tour_operator", "agency_admin")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    return db.query(TourGuide).filter(TourGuide.organization_id == org_id).all()


@router.post("/guides", response_model=TourGuideResponse, status_code=status.HTTP_201_CREATED)
def create_guide(
    payload: TourGuideCreate,
    user: User = Depends(require_roles("org_admin", "tour_operator")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    guide = TourGuide(organization_id=org_id, **payload.model_dump())
    db.add(guide)
    db.commit()
    db.refresh(guide)
    return guide


@router.get("/{package_id}", response_model=TourPackageResponse)
def get_tour(package_id: str, db: Session = Depends(get_db)):
    pkg = db.query(TourPackage).filter(TourPackage.id == package_id, TourPackage.is_deleted.is_(False)).first()
    if not pkg:
        raise NotFoundError("TourPackage", package_id)
    return pkg


@router.get("/{package_id}/schedules", response_model=list[TourScheduleResponse])
def list_schedules(package_id: str, db: Session = Depends(get_db)):
    return db.query(TourSchedule).filter(TourSchedule.package_id == package_id).order_by(TourSchedule.start_date.asc()).all()


@router.post("/{package_id}/schedules", response_model=TourScheduleResponse, status_code=status.HTTP_201_CREATED)
def create_schedule(
    package_id: str,
    payload: TourScheduleCreate,
    user: User = Depends(require_roles("org_admin", "tour_operator")),
    db: Session = Depends(get_db),
):
    pkg = db.query(TourPackage).filter(TourPackage.id == package_id).first()
    if not pkg:
        raise NotFoundError("TourPackage", package_id)
    check_resource_org(user, pkg.organization_id)
    if payload.end_date < payload.start_date:
        raise ValidationDomainError("end_date must not precede start_date")
    sched = TourSchedule(package_id=package_id, **payload.model_dump())
    db.add(sched)
    db.commit()
    db.refresh(sched)
    return sched


@router.get("/{package_id}/profitability")
def package_profitability(
    package_id: str,
    user: User = Depends(require_roles("org_admin", "tour_operator", "finance_manager")),
    db: Session = Depends(get_db),
):
    pkg = db.query(TourPackage).filter(TourPackage.id == package_id).first()
    if not pkg:
        raise NotFoundError("TourPackage", package_id)
    check_resource_org(user, pkg.organization_id)
    schedules = db.query(TourSchedule).filter(TourSchedule.package_id == package_id).all()
    total_capacity = sum(s.capacity for s in schedules)
    total_booked = sum(s.booked_count for s in schedules)
    effective_price = pkg.base_price * (1.0 - pkg.discount_percent / 100.0)
    gross_revenue = total_booked * effective_price
    total_cost = total_booked * pkg.cost_per_guest
    profit = gross_revenue - total_cost
    return {
        "package_id": pkg.id,
        "title": pkg.title,
        "effective_price_per_guest": round(effective_price, 2),
        "cost_per_guest": round(pkg.cost_per_guest, 2),
        "total_capacity": total_capacity,
        "total_booked": total_booked,
        "utilization_pct": round((total_booked / total_capacity) * 100, 2) if total_capacity else 0.0,
        "gross_revenue": round(gross_revenue, 2),
        "total_cost": round(total_cost, 2),
        "net_profit": round(profit, 2),
        "margin_pct": round((profit / gross_revenue) * 100, 2) if gross_revenue else 0.0,
    }


@router.post("/{package_id}/reviews", response_model=TourReviewResponse, status_code=status.HTTP_201_CREATED)
def add_tour_review(package_id: str, payload: TourReviewCreate, db: Session = Depends(get_db)):
    pkg = db.query(TourPackage).filter(TourPackage.id == package_id).first()
    if not pkg:
        raise NotFoundError("TourPackage", package_id)
    rev = TourReview(package_id=package_id, **payload.model_dump())
    db.add(rev)
    db.flush()
    avg_rating = db.query(func.avg(TourReview.rating)).filter(TourReview.package_id == package_id).scalar()
    if avg_rating is not None:
        pkg.rating = round(float(avg_rating), 2)
    db.commit()
    db.refresh(rev)
    return rev
