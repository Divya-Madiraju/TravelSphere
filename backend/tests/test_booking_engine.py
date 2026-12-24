from datetime import date, datetime, timedelta, timezone
import pytest
from app.core.exceptions import ConflictError
from app.models.hotel import Hotel, HotelRoom, RoomCategory
from app.models.organization import Organization
from app.models.transport import Airline, Flight
from app.services.booking_engine import create_booking, transition_booking_status


def test_booking_engine_atomic_inventory_idempotency_and_cancellation(test_db):
    org = Organization(name="Voyager Org", slug="voyager-org")
    test_db.add(org)
    test_db.flush()

    hotel = Hotel(organization_id=org.id, name="Grand Sea", city="Goa", country="India", is_sandbox=True)
    test_db.add(hotel)
    test_db.flush()
    cat = RoomCategory(hotel_id=hotel.id, name="Ocean King", base_price=150.0)
    test_db.add(cat)
    test_db.flush()
    room = HotelRoom(hotel_id=hotel.id, category_id=cat.id, room_number="202")
    test_db.add(room)

    airline = Airline(name="SkyWave", iata_code="SW", is_sandbox=True)
    test_db.add(airline)
    test_db.flush()
    dep = datetime.now(timezone.utc) + timedelta(days=12)
    flight = Flight(
        organization_id=org.id, airline_id=airline.id, flight_number="SW401",
        origin_code="BOM", origin_city="Mumbai", destination_code="GOI", destination_city="Goa",
        departure_at=dep, arrival_at=dep + timedelta(hours=1), duration_minutes=60,
        fare_price=100.0, seats_total=5, seats_available=5, is_sandbox=True,
    )
    test_db.add(flight)
    test_db.commit()

    ci = date.today() + timedelta(days=12)
    co = ci + timedelta(days=2)
    items = [
        {"service_type": "hotel", "service_id": room.id, "title": "Ocean King 2 nights", "quantity": 1, "unit_price": 300.0, "start_date": ci, "end_date": co, "is_sandbox": True},
        {"service_type": "flight", "service_id": flight.id, "title": "SW401 BOM-GOI", "quantity": 2, "unit_price": 100.0, "is_sandbox": True},
    ]
    b1 = create_booking(
        test_db, organization_id=org.id, user_id=None, booking_type="family", currency="USD",
        items_data=items, passengers_data=[{"full_name": "A. Rao"}, {"full_name": "B. Rao"}],
        travel_start_date=ci, idempotency_key="idem-123",
    )
    assert b1.subtotal == 500.0
    assert b1.tax_amount == 40.0
    assert b1.total_amount == 540.0
    assert flight.seats_available == 3

    # Duplicate idempotency key returns same booking safely
    b_dup = create_booking(
        test_db, organization_id=org.id, user_id=None, booking_type="family", currency="USD",
        items_data=items, passengers_data=[], idempotency_key="idem-123",
    )
    assert b_dup.id == b1.id

    # Double-booking same room nights must raise ConflictError
    with pytest.raises(ConflictError):
        create_booking(
            test_db, organization_id=org.id, user_id=None, booking_type="individual", currency="USD",
            items_data=[items[0]], passengers_data=[],
        )

    # Confirm then cancel releases seats and room nights
    transition_booking_status(test_db, b1, "confirmed")
    transition_booking_status(test_db, b1, "cancelled", reason="Plans changed")
    assert b1.status == "cancelled"
    assert flight.seats_available == 5

    # Invalid transition from cancelled -> confirmed must fail
    with pytest.raises(ConflictError):
        transition_booking_status(test_db, b1, "confirmed")
