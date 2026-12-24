import secrets
from datetime import date, datetime, timedelta, timezone
from typing import Optional
from sqlalchemy.orm import Session
from app.core.audit import record_audit_event
from app.core.exceptions import ConflictError, NotFoundError, ValidationDomainError
from app.core.redis_client import cache_client
from app.models.booking import Booking, BookingEvent, BookingItem, BookingPassenger, CancellationPolicy
from app.models.hotel import HotelRoom, RoomAvailability
from app.models.tour import TourSchedule
from app.models.transport import Flight

VALID_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"payment_pending", "confirmed", "cancelled", "failed"},
    "payment_pending": {"confirmed", "cancelled", "failed"},
    "confirmed": {"completed", "cancelled", "refunded"},
    "cancelled": {"refunded"},
    "completed": {"refunded"},
    "failed": {"pending", "cancelled"},
    "refunded": set(),
}

TAX_RATE = 0.08  # 8% default tourism/service tax


def generate_booking_reference(prefix: str = "TS") -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    code = secrets.token_hex(3).upper()
    return f"{prefix}-{stamp}-{code}"


def _log_event(
    db: Session,
    booking: Booking,
    event_type: str,
    message: str,
    from_status: Optional[str] = None,
    to_status: Optional[str] = None,
    actor_user_id: Optional[str] = None,
) -> None:
    db.add(
        BookingEvent(
            booking_id=booking.id,
            event_type=event_type,
            from_status=from_status,
            to_status=to_status,
            actor_user_id=actor_user_id,
            message=message,
            occurred_at=datetime.now(timezone.utc),
        )
    )


def _reserve_inventory(db: Session, booking: Booking, item: BookingItem) -> None:
    """Safely reserve room nights, flight seats, or tour capacity inside the DB transaction."""
    if item.service_type == "hotel" and item.start_date and item.end_date:
        if item.end_date <= item.start_date:
            raise ValidationDomainError("Hotel booking end_date must be after start_date")
        room = db.query(HotelRoom).filter(HotelRoom.id == item.service_id).first()
        if not room:
            raise NotFoundError("HotelRoom", item.service_id)
        nights = (item.end_date - item.start_date).days
        dates = [item.start_date + timedelta(days=i) for i in range(nights)]
        existing = (
            db.query(RoomAvailability)
            .filter(
                RoomAvailability.room_id == room.id,
                RoomAvailability.stay_date.in_(dates),
                RoomAvailability.is_available.is_(False),
            )
            .all()
        )
        if existing:
            raise ConflictError(f"Room {room.room_number} is unavailable for one or more selected dates")
        for d in dates:
            avail = (
                db.query(RoomAvailability)
                .filter(RoomAvailability.room_id == room.id, RoomAvailability.stay_date == d)
                .first()
            )
            nightly = round(item.unit_price / max(1, nights), 2) if item.quantity == 1 else item.unit_price
            if avail:
                avail.is_available = False
                avail.booking_id = booking.id
                avail.price_override = nightly
            else:
                db.add(
                    RoomAvailability(
                        room_id=room.id,
                        stay_date=d,
                        is_available=False,
                        booking_id=booking.id,
                        price_override=nightly,
                    )
                )
    elif item.service_type == "flight":
        flight = db.query(Flight).filter(Flight.id == item.service_id, Flight.is_deleted.is_(False)).first()
        if not flight:
            raise NotFoundError("Flight", item.service_id)
        if flight.status == "cancelled":
            raise ConflictError(f"Flight {flight.flight_number} has been cancelled")
        if flight.seats_available < item.quantity:
            raise ConflictError(f"Only {flight.seats_available} seats remaining on flight {flight.flight_number}")
        flight.seats_available -= item.quantity
    elif item.service_type == "tour":
        sched = db.query(TourSchedule).filter(TourSchedule.id == item.service_id).first()
        if sched:
            if sched.booked_count + item.quantity > sched.capacity:
                raise ConflictError("Tour schedule capacity exceeded")
            sched.booked_count += item.quantity


def _release_inventory(db: Session, booking: Booking) -> None:
    """Release reserved room nights, flight seats, and tour capacity on cancellation."""
    rows = db.query(RoomAvailability).filter(RoomAvailability.booking_id == booking.id).all()
    for row in rows:
        row.is_available = True
        row.booking_id = None

    for item in booking.items:
        if item.service_type == "flight":
            flight = db.query(Flight).filter(Flight.id == item.service_id).first()
            if flight:
                flight.seats_available = min(flight.seats_total, flight.seats_available + item.quantity)
        elif item.service_type == "tour":
            sched = db.query(TourSchedule).filter(TourSchedule.id == item.service_id).first()
            if sched:
                sched.booked_count = max(0, sched.booked_count - item.quantity)


def compute_cancellation_fee(db: Session, booking: Booking) -> float:
    penalty_pct = 15.0
    if booking.cancellation_policy_id:
        pol = db.query(CancellationPolicy).filter(CancellationPolicy.id == booking.cancellation_policy_id).first()
        if pol:
            if booking.travel_start_date:
                hours_until = (
                    datetime.combine(booking.travel_start_date, datetime.min.time(), tzinfo=timezone.utc)
                    - datetime.now(timezone.utc)
                ).total_seconds() / 3600.0
                penalty_pct = pol.penalty_percent_before if hours_until >= pol.free_cancel_hours else pol.penalty_percent_after
            else:
                penalty_pct = pol.penalty_percent_before
    elif booking.travel_start_date:
        days_until = (booking.travel_start_date - date.today()).days
        penalty_pct = 0.0 if days_until >= 7 else (10.0 if days_until >= 2 else 35.0)
    return round(booking.total_amount * (penalty_pct / 100.0), 2)


def create_booking(
    db: Session,
    *,
    organization_id: str,
    user_id: Optional[str],
    booking_type: str,
    currency: str,
    items_data: list[dict],
    passengers_data: list[dict],
    discount_amount: float = 0.0,
    travel_start_date: Optional[date] = None,
    travel_end_date: Optional[date] = None,
    notes: Optional[str] = None,
    idempotency_key: Optional[str] = None,
    cancellation_policy_id: Optional[str] = None,
    customer_id: Optional[str] = None,
    corporate_account_id: Optional[str] = None,
    branch_id: Optional[str] = None,
    is_sandbox: bool = False,
    actor_email: Optional[str] = None,
) -> Booking:
    if not items_data:
        raise ValidationDomainError("A booking must include at least one travel service item")

    # Idempotency guard against duplicate submissions
    if idempotency_key:
        existing = (
            db.query(Booking)
            .filter(Booking.organization_id == organization_id, Booking.idempotency_key == idempotency_key)
            .first()
        )
        if existing:
            return existing

    # Acquire distributed lock over sorted service keys to prevent double booking
    lock_tokens: list[tuple[str, str]] = []
    lock_names = sorted({f"booking:{i['service_type']}:{i['service_id']}" for i in items_data})
    try:
        for lname in lock_names:
            tok = cache_client.acquire_lock(lname, ttl_seconds=10)
            if not tok:
                raise ConflictError("Concurrent booking attempt detected for this inventory. Please retry.")
            lock_tokens.append((lname, tok))

        subtotal = 0.0
        booking = Booking(
            organization_id=organization_id,
            user_id=user_id,
            customer_id=customer_id,
            corporate_account_id=corporate_account_id,
            branch_id=branch_id,
            cancellation_policy_id=cancellation_policy_id,
            reference_code=generate_booking_reference(),
            idempotency_key=idempotency_key,
            booking_type=booking_type,
            status="pending",
            currency=currency,
            discount_amount=round(max(0.0, discount_amount), 2),
            travel_start_date=travel_start_date,
            travel_end_date=travel_end_date,
            notes=notes,
            is_sandbox=is_sandbox or any(i.get("is_sandbox", False) for i in items_data),
        )
        db.add(booking)
        db.flush()

        for raw in items_data:
            qty = int(raw.get("quantity", 1))
            unit = float(raw["unit_price"])
            if qty <= 0 or unit < 0:
                raise ValidationDomainError("Item quantity must be positive and unit_price non-negative")
            line_total = round(qty * unit, 2)
            subtotal += line_total
            item = BookingItem(
                booking_id=booking.id,
                service_type=raw["service_type"],
                service_id=raw["service_id"],
                title=raw["title"],
                quantity=qty,
                unit_price=unit,
                total_price=line_total,
                start_date=raw.get("start_date"),
                end_date=raw.get("end_date"),
                details=raw.get("details") or {},
                is_sandbox=bool(raw.get("is_sandbox", False)),
            )
            _reserve_inventory(db, booking, item)
            db.add(item)

        for p in passengers_data:
            db.add(BookingPassenger(booking_id=booking.id, **p))

        taxable = max(0.0, subtotal - booking.discount_amount)
        booking.subtotal = round(subtotal, 2)
        booking.tax_amount = round(taxable * TAX_RATE, 2)
        booking.total_amount = round(taxable + booking.tax_amount, 2)
        _log_event(db, booking, "booking.created", f"Created booking {booking.reference_code}", to_status="pending", actor_user_id=user_id)
        record_audit_event(
            db,
            action="booking.created",
            resource_type="booking",
            resource_id=booking.id,
            actor_user_id=user_id,
            actor_email=actor_email,
            organization_id=organization_id,
            details={"reference": booking.reference_code, "total": booking.total_amount},
        )
        db.commit()
        db.refresh(booking)
        return booking
    except Exception:
        db.rollback()
        raise
    finally:
        for lname, tok in lock_tokens:
            cache_client.release_lock(lname, tok)


def transition_booking_status(
    db: Session,
    booking: Booking,
    target_status: str,
    actor_user_id: Optional[str] = None,
    reason: str = "",
) -> Booking:
    allowed = VALID_TRANSITIONS.get(booking.status, set())
    if target_status not in allowed:
        raise ConflictError(f"Cannot transition booking from '{booking.status}' to '{target_status}'")
    prev = booking.status
    booking.status = target_status
    if target_status == "cancelled":
        booking.cancellation_fee = compute_cancellation_fee(db, booking)
        _release_inventory(db, booking)
    elif target_status == "refunded":
        booking.refunded_amount = round(max(0.0, booking.paid_amount - booking.cancellation_fee), 2)
    _log_event(
        db,
        booking,
        f"booking.{target_status}",
        reason or f"Status changed {prev} -> {target_status}",
        from_status=prev,
        to_status=target_status,
        actor_user_id=actor_user_id,
    )
    record_audit_event(
        db,
        action=f"booking.{target_status}",
        resource_type="booking",
        resource_id=booking.id,
        actor_user_id=actor_user_id,
        organization_id=booking.organization_id,
        details={"from": prev, "to": target_status, "reason": reason},
    )
    db.commit()
    db.refresh(booking)
    return booking
