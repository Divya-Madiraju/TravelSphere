from app.services.itinerary_service import _haversine_km, _to_minutes, estimate_route_distance_km
from app.models.itinerary import ItineraryItem


def test_itinerary_math_and_distance_helpers():
    assert _to_minutes("09:30") == 570
    assert _to_minutes("invalid") == 0
    # Paris Eiffel to Louvre ~ 3.1 km
    d = _haversine_km(48.8584, 2.2945, 48.8606, 2.3376)
    assert 2.5 < d < 4.0

    items = [
        ItineraryItem(day_id="d1", title="A", latitude=48.8584, longitude=2.2945, sequence_order=1),
        ItineraryItem(day_id="d1", title="B", latitude=48.8606, longitude=2.3376, sequence_order=2),
    ]
    assert estimate_route_distance_km(items) > 2.5
    assert estimate_route_distance_km([items[0]]) == 0.0
