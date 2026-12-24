from datetime import date, timedelta
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.auth import router as auth_router
from app.api.v1.hotel_analytics import router as analytics_router
from app.api.v1.hotels import router as hotels_router
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers
from app.models.hotel import RoomAvailability
from app.services.hotel_analytics_service import calculate_dynamic_quote


def test_hotel_kpis_adr_revpar_and_dynamic_quote(test_db):
    q = calculate_dynamic_quote(base_price=200.0, occupancy_pct=92.0, days_to_checkin=2, seasonal_multiplier=1.1)
    assert q["recommended_nightly_rate"] > 200.0
    assert q["occupancy_factor"] == 1.25

    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(hotels_router, prefix="/api/v1")
    app.include_router(analytics_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)

    reg = c.post("/api/v1/auth/register", json={
        "email": "kpi@hotel.example", "full_name": "KPI Mgr", "password": "Password123!",
        "organization_name": "KPI Stays",
    })
    h = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    hid = c.post("/api/v1/hotels", json={"name": "KPI Inn", "city": "Dubai", "country": "UAE"}, headers=h).json()["id"]
    cid = c.post(f"/api/v1/hotels/{hid}/categories", json={"name": "King", "base_price": 150.0}, headers=h).json()["id"]
    rid = c.post(f"/api/v1/hotels/{hid}/rooms", json={"category_id": cid, "room_number": "101"}, headers=h).json()["id"]

    # Record 3 sold room nights
    for d in range(3):
        test_db.add(RoomAvailability(room_id=rid, stay_date=date.today() + timedelta(days=d), is_available=False, price_override=180.0))
    test_db.commit()

    res = c.get(f"/api/v1/hotel-analytics/{hid}/kpis?window_days=10", headers=h)
    assert res.status_code == 200
    body = res.json()
    assert body["sold_room_nights"] == 3
    assert body["occupancy_rate"] == 30.0
    assert body["adr"] == 180.0
    assert body["revpar"] == 54.0
