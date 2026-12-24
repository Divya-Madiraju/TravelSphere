from datetime import date, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session
from app.api.v1.deps import check_resource_org, get_current_user, require_org_access, require_roles
from app.core.database import get_db
from app.core.exceptions import ConflictError, NotFoundError, ValidationDomainError
from app.models.auth import User
from app.models.hotel import (
    Hotel,
    HotelReview,
    HotelRoom,
    HousekeepingTask,
    RoomAvailability,
    RoomCategory,
    SeasonalRate,
)
from app.schemas.hotel import (
    HotelCreate,
    HotelResponse,
    HotelReviewCreate,
    HotelReviewResponse,
    HotelRoomCreate,
    HotelRoomResponse,
    HousekeepingTaskCreate,
    HousekeepingTaskResponse,
    RoomCategoryCreate,
    RoomCategoryResponse,
    RoomStatusUpdate,
    SeasonalRateCreate,
    SeasonalRateResponse,
)

router = APIRouter(prefix="/hotels", tags=["Hotels & Accommodations"])


@router.get("", response_model=list[HotelResponse])
def list_hotels(
    q: Optional[str] = None,
    city: Optional[str] = None,
    min_stars: Optional[int] = Query(default=None, ge=1, le=5),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    query = db.query(Hotel).filter(Hotel.is_deleted.is_(False), Hotel.is_active.is_(True))
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(or_(Hotel.name.ilike(like), Hotel.city.ilike(like), Hotel.country.ilike(like)))
    if city:
        query = query.filter(Hotel.city.ilike(f"%{city.strip()}%"))
    if min_stars:
        query = query.filter(Hotel.star_rating >= min_stars)
    return query.order_by(Hotel.guest_rating.desc()).limit(limit).all()


@router.post("", response_model=HotelResponse, status_code=status.HTTP_201_CREATED)
def create_hotel(
    payload: HotelCreate,
    user: User = Depends(require_roles("org_admin", "hotel_manager", "agency_admin")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    hotel = Hotel(organization_id=org_id, **payload.model_dump())
    db.add(hotel)
    db.commit()
    db.refresh(hotel)
    return hotel


@router.get("/{hotel_id}", response_model=HotelResponse)
def get_hotel(hotel_id: str, db: Session = Depends(get_db)):
    hotel = db.query(Hotel).filter(Hotel.id == hotel_id, Hotel.is_deleted.is_(False)).first()
    if not hotel:
        raise NotFoundError("Hotel", hotel_id)
    return hotel


@router.get("/{hotel_id}/categories", response_model=list[RoomCategoryResponse])
def list_categories(hotel_id: str, db: Session = Depends(get_db)):
    return db.query(RoomCategory).filter(RoomCategory.hotel_id == hotel_id).all()


@router.post("/{hotel_id}/categories", response_model=RoomCategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(
    hotel_id: str,
    payload: RoomCategoryCreate,
    user: User = Depends(require_roles("org_admin", "hotel_manager")),
    db: Session = Depends(get_db),
):
    hotel = db.query(Hotel).filter(Hotel.id == hotel_id, Hotel.is_deleted.is_(False)).first()
    if not hotel:
        raise NotFoundError("Hotel", hotel_id)
    check_resource_org(user, hotel.organization_id)
    cat = RoomCategory(hotel_id=hotel_id, **payload.model_dump())
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


@router.get("/{hotel_id}/rooms", response_model=list[HotelRoomResponse])
def list_rooms(hotel_id: str, db: Session = Depends(get_db)):
    return db.query(HotelRoom).filter(HotelRoom.hotel_id == hotel_id).order_by(HotelRoom.room_number.asc()).all()


@router.post("/{hotel_id}/rooms", response_model=HotelRoomResponse, status_code=status.HTTP_201_CREATED)
def create_room(
    hotel_id: str,
    payload: HotelRoomCreate,
    user: User = Depends(require_roles("org_admin", "hotel_manager")),
    db: Session = Depends(get_db),
):
    hotel = db.query(Hotel).filter(Hotel.id == hotel_id, Hotel.is_deleted.is_(False)).first()
    if not hotel:
        raise NotFoundError("Hotel", hotel_id)
    check_resource_org(user, hotel.organization_id)
    if db.query(HotelRoom).filter(HotelRoom.hotel_id == hotel_id, HotelRoom.room_number == payload.room_number).first():
        raise ConflictError(f"Room '{payload.room_number}' already exists")
    room = HotelRoom(hotel_id=hotel_id, **payload.model_dump())
    db.add(room)
    db.commit()
    db.refresh(room)
    return room


@router.patch("/{hotel_id}/rooms/{room_id}", response_model=HotelRoomResponse)
def update_room_status(
    hotel_id: str,
    room_id: str,
    payload: RoomStatusUpdate,
    user: User = Depends(require_roles("org_admin", "hotel_manager")),
    db: Session = Depends(get_db),
):
    hotel = db.query(Hotel).filter(Hotel.id == hotel_id).first()
    if not hotel:
        raise NotFoundError("Hotel", hotel_id)
    check_resource_org(user, hotel.organization_id)
    room = db.query(HotelRoom).filter(HotelRoom.id == room_id, HotelRoom.hotel_id == hotel_id).first()
    if not room:
        raise NotFoundError("Room", room_id)
    if payload.housekeeping_status:
        room.housekeeping_status = payload.housekeeping_status
    if payload.occupancy_status:
        room.occupancy_status = payload.occupancy_status
    db.commit()
    db.refresh(room)
    return room


@router.get("/{hotel_id}/availability")
def check_availability(
    hotel_id: str,
    check_in: date,
    check_out: date,
    db: Session = Depends(get_db),
):
    if check_out <= check_in:
        raise ValidationDomainError("check_out must be after check_in")
    hotel = db.query(Hotel).filter(Hotel.id == hotel_id, Hotel.is_deleted.is_(False)).first()
    if not hotel:
        raise NotFoundError("Hotel", hotel_id)
    nights = (check_out - check_in).days
    dates = [check_in + timedelta(days=i) for i in range(nights)]
    categories = {c.id: c for c in db.query(RoomCategory).filter(RoomCategory.hotel_id == hotel_id).all()}
    rooms = db.query(HotelRoom).filter(HotelRoom.hotel_id == hotel_id, HotelRoom.is_active.is_(True)).all()
    seasonal = db.query(SeasonalRate).filter(SeasonalRate.hotel_id == hotel_id, SeasonalRate.is_active.is_(True)).all()

    available_rooms = []
    for room in rooms:
        blocked = (
            db.query(RoomAvailability)
            .filter(
                RoomAvailability.room_id == room.id,
                RoomAvailability.stay_date.in_(dates),
                RoomAvailability.is_available.is_(False),
            )
            .count()
        )
        if blocked > 0:
            continue
        cat = categories.get(room.category_id)
        base = cat.base_price if cat else 120.0
        total_price = 0.0
        for d in dates:
            mult = 1.0
            for sr in seasonal:
                if sr.start_date <= d <= sr.end_date and (sr.category_id is None or sr.category_id == room.category_id):
                    mult = max(mult, sr.multiplier)
            total_price += base * mult
        available_rooms.append({
            "room_id": room.id,
            "room_number": room.room_number,
            "category_name": cat.name if cat else "Standard",
            "max_occupancy": cat.max_occupancy if cat else 2,
            "nights": nights,
            "total_price": round(total_price, 2),
            "avg_nightly_rate": round(total_price / nights, 2),
            "is_sandbox": hotel.is_sandbox,
        })
    return {
        "hotel_id": hotel_id,
        "check_in": str(check_in),
        "check_out": str(check_out),
        "available_count": len(available_rooms),
        "rooms": available_rooms,
    }


@router.get("/{hotel_id}/seasonal-rates", response_model=list[SeasonalRateResponse])
def list_seasonal_rates(hotel_id: str, db: Session = Depends(get_db)):
    return db.query(SeasonalRate).filter(SeasonalRate.hotel_id == hotel_id).all()


@router.post("/{hotel_id}/seasonal-rates", response_model=SeasonalRateResponse, status_code=status.HTTP_201_CREATED)
def create_seasonal_rate(
    hotel_id: str,
    payload: SeasonalRateCreate,
    user: User = Depends(require_roles("org_admin", "hotel_manager")),
    db: Session = Depends(get_db),
):
    hotel = db.query(Hotel).filter(Hotel.id == hotel_id).first()
    if not hotel:
        raise NotFoundError("Hotel", hotel_id)
    check_resource_org(user, hotel.organization_id)
    if payload.end_date < payload.start_date:
        raise ValidationDomainError("end_date must not precede start_date")
    rate = SeasonalRate(hotel_id=hotel_id, **payload.model_dump())
    db.add(rate)
    db.commit()
    db.refresh(rate)
    return rate


@router.get("/{hotel_id}/reviews", response_model=list[HotelReviewResponse])
def list_hotel_reviews(hotel_id: str, db: Session = Depends(get_db)):
    return db.query(HotelReview).filter(HotelReview.hotel_id == hotel_id).order_by(HotelReview.created_at.desc()).all()


@router.post("/{hotel_id}/reviews", response_model=HotelReviewResponse, status_code=status.HTTP_201_CREATED)
def add_hotel_review(
    hotel_id: str,
    payload: HotelReviewCreate,
    db: Session = Depends(get_db),
):
    hotel = db.query(Hotel).filter(Hotel.id == hotel_id, Hotel.is_deleted.is_(False)).first()
    if not hotel:
        raise NotFoundError("Hotel", hotel_id)
    review = HotelReview(hotel_id=hotel_id, **payload.model_dump())
    db.add(review)
    db.flush()
    avg_rating = db.query(func.avg(HotelReview.rating)).filter(HotelReview.hotel_id == hotel_id).scalar()
    if avg_rating is not None:
        hotel.guest_rating = round(float(avg_rating), 2)
    db.commit()
    db.refresh(review)
    return review


@router.get("/{hotel_id}/housekeeping", response_model=list[HousekeepingTaskResponse])
def list_housekeeping(
    hotel_id: str,
    user: User = Depends(require_roles("org_admin", "hotel_manager")),
    db: Session = Depends(get_db),
):
    hotel = db.query(Hotel).filter(Hotel.id == hotel_id).first()
    if not hotel:
        raise NotFoundError("Hotel", hotel_id)
    check_resource_org(user, hotel.organization_id)
    return db.query(HousekeepingTask).filter(HousekeepingTask.hotel_id == hotel_id).order_by(HousekeepingTask.created_at.desc()).all()


@router.post("/{hotel_id}/housekeeping", response_model=HousekeepingTaskResponse, status_code=status.HTTP_201_CREATED)
def create_housekeeping_task(
    hotel_id: str,
    payload: HousekeepingTaskCreate,
    user: User = Depends(require_roles("org_admin", "hotel_manager")),
    db: Session = Depends(get_db),
):
    hotel = db.query(Hotel).filter(Hotel.id == hotel_id).first()
    if not hotel:
        raise NotFoundError("Hotel", hotel_id)
    check_resource_org(user, hotel.organization_id)
    task = HousekeepingTask(hotel_id=hotel_id, **payload.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task
