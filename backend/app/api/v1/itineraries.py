import secrets
from datetime import date, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session
from app.api.v1.deps import get_current_user
from app.core.database import get_db
from app.core.exceptions import ForbiddenError, NotFoundError, ValidationDomainError
from app.models.auth import User
from app.models.itinerary import Itinerary, ItineraryDay, ItineraryItem
from app.services.itinerary_pdf import render_itinerary_pdf
from app.services.itinerary_service import (
    detect_schedule_conflicts,
    estimate_route_distance_km,
    optimize_day_route,
    recalculate_itinerary_cost,
)

router = APIRouter(prefix="/itineraries", tags=["Itinerary Planning"])


class ItineraryItemCreate(BaseModel):
    title: str
    category: str = "activity"
    location: str = ""
    start_time: str = "09:00"
    end_time: str = "11:00"
    duration_minutes: int = Field(default=120, gt=0)
    estimated_cost: float = Field(default=0.0, ge=0)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    notes: Optional[str] = None


class ItineraryItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    day_id: str
    title: str
    category: str
    location: str
    start_time: str
    end_time: str
    duration_minutes: int
    estimated_cost: float
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    sequence_order: int
    notes: Optional[str] = None


class ItineraryDayResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    day_number: int
    plan_date: date
    city: str
    theme: Optional[str] = None
    items: list[ItineraryItemResponse] = Field(default_factory=list)


class ItineraryCreate(BaseModel):
    title: str
    destinations_csv: str = ""
    start_date: date
    end_date: date
    budget_limit: float = Field(default=2500.0, gt=0)
    travelers_count: int = Field(default=2, ge=1)
    booking_id: Optional[str] = None
    notes: Optional[str] = None


class ItineraryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    user_id: str
    booking_id: Optional[str] = None
    title: str
    destinations_csv: str
    start_date: date
    end_date: date
    budget_limit: float
    estimated_cost: float
    travelers_count: int
    share_token: Optional[str] = None
    is_public: bool
    notes: Optional[str] = None
    days: list[ItineraryDayResponse] = Field(default_factory=list)


def _check_access(itin: Itinerary, user: User) -> None:
    if itin.user_id == user.id or "super_admin" in user.role_names:
        return
    if user.organization_id and itin.organization_id == user.organization_id and set(user.role_names).intersection({"org_admin", "agency_admin", "agent"}):
        return
    raise ForbiddenError("Access to itinerary denied")


@router.get("", response_model=list[ItineraryResponse])
def list_itineraries(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(Itinerary).filter(Itinerary.is_deleted.is_(False))
    if "super_admin" not in user.role_names:
        if user.organization_id and set(user.role_names).intersection({"org_admin", "agency_admin", "agent"}):
            q = q.filter(Itinerary.organization_id == user.organization_id)
        else:
            q = q.filter(Itinerary.user_id == user.id)
    return q.order_by(Itinerary.start_date.desc()).all()


@router.post("", response_model=ItineraryResponse, status_code=status.HTTP_201_CREATED)
def create_itinerary(payload: ItineraryCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.end_date < payload.start_date:
        raise ValidationDomainError("end_date must not precede start_date")
    days_count = (payload.end_date - payload.start_date).days + 1
    if days_count > 60:
        raise ValidationDomainError("Itinerary cannot exceed 60 days")
    itin = Itinerary(
        organization_id=user.organization_id,
        user_id=user.id,
        **payload.model_dump(),
    )
    db.add(itin)
    db.flush()
    cities = [c.strip() for c in payload.destinations_csv.split(",") if c.strip()]
    for i in range(days_count):
        city = cities[min(i, len(cities) - 1)] if cities else ""
        db.add(ItineraryDay(itinerary_id=itin.id, day_number=i + 1, plan_date=payload.start_date + timedelta(days=i), city=city))
    db.commit()
    db.refresh(itin)
    return itin


@router.get("/{itinerary_id}", response_model=ItineraryResponse)
def get_itinerary(itinerary_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    itin = db.query(Itinerary).filter(Itinerary.id == itinerary_id, Itinerary.is_deleted.is_(False)).first()
    if not itin:
        raise NotFoundError("Itinerary", itinerary_id)
    _check_access(itin, user)
    return itin


@router.post("/{itinerary_id}/days/{day_id}/items", response_model=ItineraryItemResponse, status_code=status.HTTP_201_CREATED)
def add_itinerary_item(
    itinerary_id: str,
    day_id: str,
    payload: ItineraryItemCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    itin = db.query(Itinerary).filter(Itinerary.id == itinerary_id, Itinerary.is_deleted.is_(False)).first()
    if not itin:
        raise NotFoundError("Itinerary", itinerary_id)
    _check_access(itin, user)
    day = db.query(ItineraryDay).filter(ItineraryDay.id == day_id, ItineraryDay.itinerary_id == itinerary_id).first()
    if not day:
        raise NotFoundError("ItineraryDay", day_id)
    seq = len(day.items) + 1
    item = ItineraryItem(day_id=day_id, sequence_order=seq, **payload.model_dump())
    db.add(item)
    db.flush()
    recalculate_itinerary_cost(itin)
    db.commit()
    db.refresh(item)
    return item


@router.get("/{itinerary_id}/conflicts")
def check_conflicts(itinerary_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    itin = db.query(Itinerary).filter(Itinerary.id == itinerary_id, Itinerary.is_deleted.is_(False)).first()
    if not itin:
        raise NotFoundError("Itinerary", itinerary_id)
    _check_access(itin, user)
    conflicts = detect_schedule_conflicts(itin)
    return {
        "itinerary_id": itin.id,
        "has_conflicts": len(conflicts) > 0,
        "over_budget": itin.estimated_cost > itin.budget_limit,
        "budget_variance": round(itin.budget_limit - itin.estimated_cost, 2),
        "conflicts": conflicts,
    }


@router.post("/{itinerary_id}/days/{day_id}/optimize")
def optimize_day(
    itinerary_id: str,
    day_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    itin = db.query(Itinerary).filter(Itinerary.id == itinerary_id, Itinerary.is_deleted.is_(False)).first()
    if not itin:
        raise NotFoundError("Itinerary", itinerary_id)
    _check_access(itin, user)
    day = db.query(ItineraryDay).filter(ItineraryDay.id == day_id, ItineraryDay.itinerary_id == itinerary_id).first()
    if not day:
        raise NotFoundError("ItineraryDay", day_id)
    before_km = estimate_route_distance_km(day.items)
    ordered = optimize_day_route(day)
    after_km = estimate_route_distance_km(ordered)
    db.commit()
    return {
        "day_id": day.id,
        "distance_before_km": before_km,
        "distance_after_km": after_km,
        "optimized_order": [i.title for i in ordered],
    }


@router.post("/{itinerary_id}/share")
def create_share_link(itinerary_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    itin = db.query(Itinerary).filter(Itinerary.id == itinerary_id, Itinerary.is_deleted.is_(False)).first()
    if not itin:
        raise NotFoundError("Itinerary", itinerary_id)
    _check_access(itin, user)
    if not itin.share_token:
        itin.share_token = secrets.token_urlsafe(16)
    itin.is_public = True
    db.commit()
    return {"share_token": itin.share_token, "share_path": f"/itineraries/shared/{itin.share_token}"}


@router.get("/shared/{share_token}", response_model=ItineraryResponse)
def get_shared_itinerary(share_token: str, db: Session = Depends(get_db)):
    itin = db.query(Itinerary).filter(Itinerary.share_token == share_token, Itinerary.is_public.is_(True), Itinerary.is_deleted.is_(False)).first()
    if not itin:
        raise NotFoundError("Shared itinerary", share_token)
    return itin


@router.get("/{itinerary_id}/export-pdf")
def export_itinerary_pdf(itinerary_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    itin = db.query(Itinerary).filter(Itinerary.id == itinerary_id, Itinerary.is_deleted.is_(False)).first()
    if not itin:
        raise NotFoundError("Itinerary", itinerary_id)
    _check_access(itin, user)
    pdf_bytes = render_itinerary_pdf(itin)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="itinerary-{itin.id[:8]}.pdf"'},
    )
