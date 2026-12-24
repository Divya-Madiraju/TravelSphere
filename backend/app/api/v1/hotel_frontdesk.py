"""Hotel front-desk check-in, check-out, and automatic turnover housekeeping creation."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.api.v1.deps import check_resource_org, require_roles
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.auth import User
from app.models.hotel import Hotel, HotelRoom, HousekeepingTask

router = APIRouter(prefix="/hotel-frontdesk", tags=["Hotel Front Desk"])


@router.post("/{hotel_id}/rooms/{room_id}/check-in")
def check_in_room(
    hotel_id: str,
    room_id: str,
    user: User = Depends(require_roles("org_admin", "hotel_manager", "agent")),
    db: Session = Depends(get_db),
):
    hotel = db.query(Hotel).filter(Hotel.id == hotel_id).first()
    if not hotel:
        raise NotFoundError("Hotel", hotel_id)
    check_resource_org(user, hotel.organization_id)
    room = db.query(HotelRoom).filter(HotelRoom.id == room_id, HotelRoom.hotel_id == hotel_id).first()
    if not room:
        raise NotFoundError("HotelRoom", room_id)
    room.occupancy_status = "occupied"
    db.commit()
    return {"room_id": room.id, "room_number": room.room_number, "occupancy_status": room.occupancy_status}


@router.post("/{hotel_id}/rooms/{room_id}/check-out")
def check_out_room(
    hotel_id: str,
    room_id: str,
    user: User = Depends(require_roles("org_admin", "hotel_manager", "agent")),
    db: Session = Depends(get_db),
):
    hotel = db.query(Hotel).filter(Hotel.id == hotel_id).first()
    if not hotel:
        raise NotFoundError("Hotel", hotel_id)
    check_resource_org(user, hotel.organization_id)
    room = db.query(HotelRoom).filter(HotelRoom.id == room_id, HotelRoom.hotel_id == hotel_id).first()
    if not room:
        raise NotFoundError("HotelRoom", room_id)
    room.occupancy_status = "available"
    room.housekeeping_status = "dirty"
    task = HousekeepingTask(hotel_id=hotel_id, room_id=room.id, task_type="turnover", status="pending", notes="Auto-created on guest check-out")
    db.add(task)
    db.commit()
    db.refresh(task)
    return {"room_id": room.id, "occupancy_status": room.occupancy_status, "housekeeping_status": room.housekeeping_status, "turnover_task_id": task.id}


@router.get("/{hotel_id}/room-summary")
def room_status_summary(
    hotel_id: str,
    user: User = Depends(require_roles("org_admin", "hotel_manager")),
    db: Session = Depends(get_db),
):
    hotel = db.query(Hotel).filter(Hotel.id == hotel_id).first()
    if not hotel:
        raise NotFoundError("Hotel", hotel_id)
    check_resource_org(user, hotel.organization_id)
    rooms = db.query(HotelRoom).filter(HotelRoom.hotel_id == hotel_id).all()
    occ: dict[str, int] = {}
    hk: dict[str, int] = {}
    for r in rooms:
        occ[r.occupancy_status] = occ.get(r.occupancy_status, 0) + 1
        hk[r.housekeeping_status] = hk.get(r.housekeeping_status, 0) + 1
    return {"hotel_id": hotel_id, "total_rooms": len(rooms), "by_occupancy": occ, "by_housekeeping": hk}
