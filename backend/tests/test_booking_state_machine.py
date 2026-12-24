from app.services.booking_engine import generate_booking_reference, VALID_TRANSITIONS


def test_booking_reference_format_and_state_machine():
    ref1 = generate_booking_reference("TS")
    ref2 = generate_booking_reference("TS")
    assert ref1.startswith("TS-")
    assert len(ref1) == 18
    assert ref1 != ref2

    assert "confirmed" in VALID_TRANSITIONS["pending"]
    assert "cancelled" in VALID_TRANSITIONS["confirmed"]
    assert VALID_TRANSITIONS["refunded"] == set()
