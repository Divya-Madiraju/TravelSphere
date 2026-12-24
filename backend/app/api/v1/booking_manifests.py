"""Booking passenger manifest CSV export."""
import csv
from io import StringIO
from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session
from app.api.v1.deps import check_resource_org, require_roles
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.auth import User
from app.models.booking import Booking

router = APIRouter(prefix="/booking-manifests", tags=["Booking Manifests"])


@router.get("/{booking_id}/csv")
def export_passenger_manifest(
    booking_id: str,
    user: User = Depends(require_roles("org_admin", "agency_admin", "agent", "tour_operator", "hotel_manager")),
    db: Session = Depends(get_db),
):
    booking = db.query(Booking).filter(Booking.id == booking_id, Booking.is_deleted.is_(False)).first()
    if not booking:
        raise NotFoundError("Booking", booking_id)
    check_resource_org(user, booking.organization_id)
    buf = StringIO()
    w = csv.writer(buf)
    w.writerow(["Reference", "Passenger Name", "Type", "Email", "Phone", "Nationality", "Seat Pref", "Meal Pref"])
    for p in booking.passengers:
        w.writerow([booking.reference_code, p.full_name, p.passenger_type, p.email or "", p.phone or "", p.nationality or "", p.seat_preference or "", p.meal_preference or ""])
    return Response(
        content=buf.getvalue().encode("utf-8"),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="manifest-{booking.reference_code}.csv"'},
    )
