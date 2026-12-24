from datetime import date, timedelta
from concurrent.futures import ThreadPoolExecutor
from app.core.exceptions import ConflictError
from app.models.hotel import Hotel, HotelRoom, RoomCategory
from app.models.organization import Organization
from app.services.booking_engine import create_booking


def test_idempotency_and_duplicate_booking_prevention(test_db):
    org = Organization(name="Concurrency Org", slug="concurrency-org")
    test_db.add(org)
    test_db.flush()
    h = Hotel(organization_id=org.id, name="Sync Hotel", city="Berlin", country="Germany")
    test_db.add(h)
    test_db.flush()
    cat = RoomCategory(hotel_id=h.id, name="Twin", base_price=140.0)
    test_db.add(cat)
    test_db.flush()
    rm = HotelRoom(hotel_id=h.id, category_id=cat.id, room_number="501")
    test_db.add(rm)
    test_db.commit()

    ci = date.today() + timedelta(days=9)
    co = ci + timedelta(days=2)
    item = [{"service_type": "hotel", "service_id": rm.id, "title": "Twin", "quantity": 1, "unit_price": 280.0, "start_date": ci, "end_date": co}]

    first = create_booking(test_db, organization_id=org.id, user_id=None, booking_type="individual", currency="USD", items_data=item, passengers_data=[], idempotency_key="unique-op-1")
    # Same idempotency key returns identical booking
    replay = create_booking(test_db, organization_id=org.id, user_id=None, booking_type="individual", currency="USD", items_data=item, passengers_data=[], idempotency_key="unique-op-1")
    assert replay.id == first.id

    # Different idempotency key targeting same room dates MUST raise ConflictError
    blocked = 0
    for attempt in range(3):
        try:
            create_booking(test_db, organization_id=org.id, user_id=None, booking_type="individual", currency="USD", items_data=item, passengers_data=[], idempotency_key=f"race-{attempt}")
        except ConflictError:
            blocked += 1
    assert blocked == 3
