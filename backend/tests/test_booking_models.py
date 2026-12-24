from datetime import date, timedelta
from app.models.booking import Booking, BookingItem, BookingPassenger, CancellationPolicy
from app.models.organization import Organization


def test_booking_models_persistence(test_db):
    org = Organization(name="Test Org", slug="test-org-bm")
    test_db.add(org)
    test_db.flush()
    pol = CancellationPolicy(organization_id=org.id, name="Flexible", free_cancel_hours=48, penalty_percent_after=20.0)
    test_db.add(pol)
    test_db.flush()
    b = Booking(
        organization_id=org.id,
        cancellation_policy_id=pol.id,
        reference_code="TS-20261224-ABC123",
        subtotal=500.0,
        tax_amount=40.0,
        total_amount=540.0,
        travel_start_date=date.today() + timedelta(days=10),
        is_sandbox=True,
    )
    b.items.append(BookingItem(service_type="hotel", service_id="room-1", title="Suite", quantity=2, unit_price=250.0, total_price=500.0))
    b.passengers.append(BookingPassenger(full_name="Jordan Blake", passenger_type="adult"))
    test_db.add(b)
    test_db.commit()
    fetched = test_db.query(Booking).filter_by(reference_code="TS-20261224-ABC123").first()
    assert fetched is not None
    assert len(fetched.items) == 1
    assert len(fetched.passengers) == 1
