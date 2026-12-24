from datetime import date, timedelta
from sqlalchemy.orm import Session
from app.models.hotel import Hotel, HotelRoom, RoomAvailability, RoomCategory, SeasonalRate


def compute_hotel_kpis(db: Session, hotel: Hotel, window_days: int = 30) -> dict:
    """Compute real Occupancy, ADR, and RevPAR for a hotel over the upcoming/recent window."""
    rooms = db.query(HotelRoom).filter(HotelRoom.hotel_id == hotel.id, HotelRoom.is_active.is_(True)).all()
    categories = {c.id: c for c in db.query(RoomCategory).filter(RoomCategory.hotel_id == hotel.id).all()}
    total_rooms = len(rooms)
    if total_rooms == 0:
        return {
            "hotel_id": hotel.id,
            "hotel_name": hotel.name,
            "total_rooms": 0,
            "available_room_nights": 0,
            "sold_room_nights": 0,
            "occupancy_rate": 0.0,
            "adr": 0.0,
            "revpar": 0.0,
            "projected_revenue": 0.0,
            "suggested_price_adjustment_pct": 0.0,
        }

    today = date.today()
    start = today - timedelta(days=window_days // 2)
    end = start + timedelta(days=window_days - 1)
    room_ids = [r.id for r in rooms]
    room_cat_map = {r.id: categories.get(r.category_id) for r in rooms}

    sold_rows = (
        db.query(RoomAvailability)
        .filter(
            RoomAvailability.room_id.in_(room_ids),
            RoomAvailability.stay_date >= start,
            RoomAvailability.stay_date <= end,
            RoomAvailability.is_available.is_(False),
        )
        .all()
    )
    total_room_nights = total_rooms * window_days
    sold_nights = len(sold_rows)
    revenue = 0.0
    for row in sold_rows:
        if row.price_override is not None:
            revenue += float(row.price_override)
        else:
            cat = room_cat_map.get(row.room_id)
            revenue += float(cat.base_price if cat else 120.0)

    occupancy_rate = (sold_nights / total_room_nights) * 100.0 if total_room_nights else 0.0
    adr = (revenue / sold_nights) if sold_nights else 0.0
    revpar = (revenue / total_room_nights) if total_room_nights else 0.0

    # Advisory dynamic pricing recommendation (never auto-modifies live rates)
    if occupancy_rate >= 85:
        adj_pct = 12.0
    elif occupancy_rate >= 70:
        adj_pct = 6.0
    elif occupancy_rate < 35:
        adj_pct = -8.0
    else:
        adj_pct = 0.0

    return {
        "hotel_id": hotel.id,
        "hotel_name": hotel.name,
        "total_rooms": total_rooms,
        "available_room_nights": total_room_nights,
        "sold_room_nights": sold_nights,
        "occupancy_rate": round(occupancy_rate, 2),
        "adr": round(adr, 2),
        "revpar": round(revpar, 2),
        "projected_revenue": round(revenue, 2),
        "suggested_price_adjustment_pct": adj_pct,
        "note": "Advisory only; price changes require authorized approval.",
    }


def calculate_dynamic_quote(base_price: float, occupancy_pct: float, days_to_checkin: int, seasonal_multiplier: float = 1.0) -> dict:
    """Compute an explainable dynamic room rate quote without modifying stored prices."""
    occ_factor = 1.0
    if occupancy_pct >= 90:
        occ_factor = 1.25
    elif occupancy_pct >= 75:
        occ_factor = 1.12
    elif occupancy_pct < 30:
        occ_factor = 0.90

    lead_factor = 1.08 if days_to_checkin <= 3 else (0.95 if days_to_checkin >= 45 else 1.0)
    recommended = round(base_price * seasonal_multiplier * occ_factor * lead_factor, 2)
    return {
        "base_price": round(base_price, 2),
        "seasonal_multiplier": seasonal_multiplier,
        "occupancy_factor": occ_factor,
        "lead_time_factor": lead_factor,
        "recommended_nightly_rate": recommended,
        "delta_percent": round(((recommended - base_price) / base_price) * 100.0, 2) if base_price else 0.0,
    }
