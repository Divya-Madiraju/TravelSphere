from datetime import date, timedelta
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.auth import router as auth_router
from app.api.v1.hotels import router as hotels_router
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers


def test_hotel_rooms_seasonal_rates_availability_and_housekeeping(test_db):
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(hotels_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)

    reg = c.post("/api/v1/auth/register", json={
        "email": "hm@hotel.example", "full_name": "Hotel Manager", "password": "Password123!",
        "organization_name": "Azure Resorts",
    })
    h = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    hotel = c.post("/api/v1/hotels", json={
        "name": "Azure Bay Hotel", "city": "Lisbon", "country": "Portugal", "star_rating": 5, "is_sandbox": True,
    }, headers=h)
    assert hotel.status_code == 201
    hid = hotel.json()["id"]

    cat = c.post(f"/api/v1/hotels/{hid}/categories", json={"name": "Deluxe Suite", "base_price": 200.0, "max_occupancy": 3}, headers=h)
    cid = cat.json()["id"]
    room = c.post(f"/api/v1/hotels/{hid}/rooms", json={"category_id": cid, "room_number": "301", "floor": 3}, headers=h)
    rid = room.json()["id"]

    ci = date.today() + timedelta(days=5)
    co = ci + timedelta(days=3)
    c.post(f"/api/v1/hotels/{hid}/seasonal-rates", json={
        "name": "Peak Holiday", "start_date": str(ci), "end_date": str(co), "multiplier": 1.25,
    }, headers=h)

    avail = c.get(f"/api/v1/hotels/{hid}/availability?check_in={ci}&check_out={co}")
    assert avail.status_code == 200
    assert avail.json()["available_count"] == 1
    assert avail.json()["rooms"][0]["total_price"] == 750.0  # 3 nights * 200 * 1.25

    task = c.post(f"/api/v1/hotels/{hid}/housekeeping", json={"room_id": rid, "assigned_to": "Elena"}, headers=h)
    assert task.status_code == 201
    upd = c.patch(f"/api/v1/hotels/{hid}/rooms/{rid}", json={"housekeeping_status": "cleaning"}, headers=h)
    assert upd.json()["housekeeping_status"] == "cleaning"
