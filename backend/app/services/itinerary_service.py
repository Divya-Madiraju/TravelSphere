import math
from typing import Optional
from app.models.itinerary import Itinerary, ItineraryDay, ItineraryItem


def _to_minutes(hhmm: str) -> int:
    try:
        h, m = hhmm.strip().split(":", 1)
        return int(h) * 60 + int(m)
    except Exception:
        return 0


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def detect_schedule_conflicts(itinerary: Itinerary) -> list[dict]:
    """Detect overlapping time slots and tight travel gaps within each itinerary day."""
    conflicts: list[dict] = []
    for day in sorted(itinerary.days, key=lambda d: d.day_number):
        ordered = sorted(day.items, key=lambda i: (_to_minutes(i.start_time), _to_minutes(i.end_time)))
        for idx in range(len(ordered) - 1):
            a, b = ordered[idx], ordered[idx + 1]
            a_end = _to_minutes(a.end_time)
            b_start = _to_minutes(b.start_time)
            if a_end > b_start:
                conflicts.append({
                    "day_number": day.day_number,
                    "severity": "error",
                    "type": "time_overlap",
                    "message": f"'{a.title}' ({a.start_time}-{a.end_time}) overlaps with '{b.title}' ({b.start_time}-{b.end_time})",
                })
            elif (
                a.latitude is not None
                and a.longitude is not None
                and b.latitude is not None
                and b.longitude is not None
            ):
                dist_km = _haversine_km(a.latitude, a.longitude, b.latitude, b.longitude)
                est_travel_min = int(dist_km / 30.0 * 60)  # conservative city transit speed
                gap_min = b_start - a_end
                if est_travel_min > gap_min and dist_km > 3.0:
                    conflicts.append({
                        "day_number": day.day_number,
                        "severity": "warning",
                        "type": "travel_time",
                        "message": f"Only {gap_min}m gap between '{a.title}' and '{b.title}' (~{round(dist_km, 1)} km / {est_travel_min}m transit)",
                    })
    return conflicts


def optimize_day_route(day: ItineraryDay) -> list[ItineraryItem]:
    """Nearest-neighbor route optimization for items with coordinates."""
    with_coords = [i for i in day.items if i.latitude is not None and i.longitude is not None]
    without_coords = [i for i in day.items if i.latitude is None or i.longitude is None]
    if len(with_coords) <= 2:
        return sorted(day.items, key=lambda i: i.sequence_order)

    remaining = sorted(with_coords, key=lambda i: i.sequence_order)
    route = [remaining.pop(0)]
    while remaining:
        last = route[-1]
        nearest_idx = min(
            range(len(remaining)),
            key=lambda idx: _haversine_km(last.latitude or 0, last.longitude or 0, remaining[idx].latitude or 0, remaining[idx].longitude or 0),
        )
        route.append(remaining.pop(nearest_idx))

    combined = route + without_coords
    for seq, item in enumerate(combined, start=1):
        item.sequence_order = seq
    return combined


def recalculate_itinerary_cost(itinerary: Itinerary) -> float:
    total = 0.0
    for d in itinerary.days:
        for item in d.items:
            total += float(item.estimated_cost or 0.0)
    itinerary.estimated_cost = round(total, 2)
    return itinerary.estimated_cost


def estimate_route_distance_km(items: list[ItineraryItem]) -> float:
    pts = [(i.latitude, i.longitude) for i in sorted(items, key=lambda x: x.sequence_order) if i.latitude is not None and i.longitude is not None]
    if len(pts) < 2:
        return 0.0
    return round(sum(_haversine_km(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]) for i in range(len(pts) - 1)), 2)
