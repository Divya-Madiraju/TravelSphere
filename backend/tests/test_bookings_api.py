from datetime import date, timedelta
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.auth import router as auth_router
from app.api.v1.bookings import router as bookings_router
from app.api.v1.hotels import router as hotels_router
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers


def test_booking_api_lifecycle(test_db):
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(hotels_router, prefix="/api/v1")
    app.include_router(bookings_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)

    reg = c.post("/api/v1/auth/register", json={
        "email": "ops@bk.example", "full_name": "Booking Ops", "password": "Password123!",
        "organization_name": "Atlas Bookings",
    })
    h = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    hid = c.post("/api/v1/hotels", json={"name": "Atlas Inn", "city": "Rome", "country": "Italy", "is_sandbox": True}, headers=h).json()["id"]
    cid = c.post(f"/api/v1/hotels/{hid}/categories", json={"name": "Standard", "base_price": 120.0}, headers=h).json()["id"]
    rid = c.post(f"/api/v1/hotels/{hid}/rooms", json={"category_id": cid, "room_number": "105"}, headers=h).json()["id"]

    ci = date.today() + timedelta(days=15)
    co = ci + timedelta(days=2)
    bk = c.post("/api/v1/bookings", json={
        "booking_type": "individual", "travel_start_date": str(ci), "travel_end_date": str(co),
        "items": [{"service_type": "hotel", "service_id": rid, "title": "Atlas Inn", "quantity": 1, "unit_price": 240.0, "start_date": str(ci), "end_date": str(co), "is_sandbox": True}],
        "passengers": [{"full_name": "Elena Rossi"}],
    }, headers=h)
    assert bk.status_code == 201
    bid = bk.json()["id"]

    assert c.post(f"/api/v1/bookings/{bid}/confirm", headers=h).json()["status"] == "confirmed"
    prev = c.get(f"/api/v1/bookings/{bid}/cancellation-preview", headers=h)
    assert prev.status_code == 200
    assert prev.json()["estimated_cancellation_fee"] == 0.0
    assert c.post(f"/api/v1/bookings/{bid}/cancel", headers=h).json()["status"] == "cancelled"
    assert c.get("/api/v1/bookings", headers=h).json()["total"] == 1
