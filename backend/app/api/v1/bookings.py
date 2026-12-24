from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.api.v1.deps import check_resource_org, get_current_user, require_org_access, require_roles
from app.core.database import get_db
from app.core.exceptions import ForbiddenError, NotFoundError
from app.core.pagination import paginate
from app.models.auth import User
from app.models.booking import Booking, BookingPassenger, CancellationPolicy
from app.models.organization import Organization
from app.schemas.booking import (
    BookingCreate,
    BookingModifyRequest,
    BookingResponse,
    BookingStatusRequest,
    CancellationPolicyCreate,
    CancellationPolicyResponse,
)
from app.services.booking_engine import (
    compute_cancellation_fee,
    create_booking,
    transition_booking_status,
)

router = APIRouter(prefix="/bookings", tags=["Travel Bookings"])


def _resolve_booking_org(db: Session, user: User) -> str:
    if user.organization_id:
        return user.organization_id
    # Standalone travellers default to the first active platform organization
    org = db.query(Organization).filter(Organization.is_deleted.is_(False), Organization.is_active.is_(True)).first()
    if not org:
        raise ForbiddenError("No active organization available to accept bookings")
    return org.id


@router.get("/policies", response_model=list[CancellationPolicyResponse])
def list_policies(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    org_id = _resolve_booking_org(db, user)
    return db.query(CancellationPolicy).filter(CancellationPolicy.organization_id == org_id).all()


@router.post("/policies", response_model=CancellationPolicyResponse, status_code=status.HTTP_201_CREATED)
def create_policy(
    payload: CancellationPolicyCreate,
    user: User = Depends(require_roles("org_admin", "agency_admin", "hotel_manager")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    pol = CancellationPolicy(organization_id=org_id, **payload.model_dump())
    db.add(pol)
    db.commit()
    db.refresh(pol)
    return pol


@router.post("", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
def create_new_booking(
    payload: BookingCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org_id = _resolve_booking_org(db, user)
    return create_booking(
        db,
        organization_id=org_id,
        user_id=user.id,
        booking_type=payload.booking_type,
        currency=payload.currency,
        items_data=[item.model_dump() for item in payload.items],
        passengers_data=[p.model_dump() for p in payload.passengers],
        discount_amount=payload.discount_amount,
        travel_start_date=payload.travel_start_date,
        travel_end_date=payload.travel_end_date,
        notes=payload.notes,
        idempotency_key=payload.idempotency_key,
        cancellation_policy_id=payload.cancellation_policy_id,
        customer_id=payload.customer_id,
        corporate_account_id=payload.corporate_account_id,
        branch_id=payload.branch_id,
        is_sandbox=payload.is_sandbox,
        actor_email=user.email,
    )


@router.get("")
def list_bookings(
    q: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    booking_type: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Booking).filter(Booking.is_deleted.is_(False))
    roles = set(user.role_names)
    if "super_admin" in roles:
        pass
    elif roles == {"traveller"} or not user.organization_id:
        query = query.filter(Booking.user_id == user.id)
    else:
        query = query.filter(Booking.organization_id == user.organization_id)

    if q:
        like = f"%{q.strip()}%"
        query = query.filter(or_(Booking.reference_code.ilike(like), Booking.notes.ilike(like)))
    if status_filter:
        query = query.filter(Booking.status == status_filter)
    if booking_type:
        query = query.filter(Booking.booking_type == booking_type)

    total = query.count()
    rows = query.order_by(Booking.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    items = [BookingResponse.model_validate(r).model_dump(mode="json") for r in rows]
    return paginate(items, total, page, page_size).model_dump()


def _get_accessible_booking(db: Session, booking_id: str, user: User) -> Booking:
    booking = db.query(Booking).filter(Booking.id == booking_id, Booking.is_deleted.is_(False)).first()
    if not booking:
        raise NotFoundError("Booking", booking_id)
    if "super_admin" in user.role_names or booking.user_id == user.id:
        return booking
    check_resource_org(user, booking.organization_id)
    return booking


@router.get("/{booking_id}", response_model=BookingResponse)
def get_booking(booking_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _get_accessible_booking(db, booking_id, user)


@router.get("/{booking_id}/cancellation-preview")
def preview_cancellation(booking_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    booking = _get_accessible_booking(db, booking_id, user)
    fee = compute_cancellation_fee(db, booking)
    return {
        "booking_id": booking.id,
        "reference_code": booking.reference_code,
        "total_amount": booking.total_amount,
        "paid_amount": booking.paid_amount,
        "estimated_cancellation_fee": fee,
        "estimated_refund": round(max(0.0, booking.paid_amount - fee), 2),
    }


@router.patch("/{booking_id}", response_model=BookingResponse)
def modify_booking(
    booking_id: str,
    payload: BookingModifyRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    booking = _get_accessible_booking(db, booking_id, user)
    if payload.travel_start_date is not None:
        booking.travel_start_date = payload.travel_start_date
    if payload.travel_end_date is not None:
        booking.travel_end_date = payload.travel_end_date
    if payload.notes is not None:
        booking.notes = payload.notes
    if payload.passengers is not None:
        db.query(BookingPassenger).filter(BookingPassenger.booking_id == booking.id).delete()
        for p in payload.passengers:
            db.add(BookingPassenger(booking_id=booking.id, **p.model_dump()))
    db.commit()
    db.refresh(booking)
    return booking


@router.post("/{booking_id}/confirm", response_model=BookingResponse)
def confirm_booking(
    booking_id: str,
    payload: BookingStatusRequest = BookingStatusRequest(),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    booking = _get_accessible_booking(db, booking_id, user)
    return transition_booking_status(db, booking, "confirmed", actor_user_id=user.id, reason=payload.reason)


@router.post("/{booking_id}/cancel", response_model=BookingResponse)
def cancel_booking(
    booking_id: str,
    payload: BookingStatusRequest = BookingStatusRequest(),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    booking = _get_accessible_booking(db, booking_id, user)
    return transition_booking_status(db, booking, "cancelled", actor_user_id=user.id, reason=payload.reason)


@router.post("/{booking_id}/complete", response_model=BookingResponse)
def complete_booking(
    booking_id: str,
    payload: BookingStatusRequest = BookingStatusRequest(),
    user: User = Depends(require_roles("org_admin", "agency_admin", "agent", "hotel_manager")),
    db: Session = Depends(get_db),
):
    booking = _get_accessible_booking(db, booking_id, user)
    return transition_booking_status(db, booking, "completed", actor_user_id=user.id, reason=payload.reason)
