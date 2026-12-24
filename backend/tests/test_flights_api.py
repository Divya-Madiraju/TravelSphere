from datetime import datetime, timedelta, timezone
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.auth import router as auth_router
from app.api.v1.flights import router as flights_router
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers


def test_flights_search_and_fare_comparison(test_db):
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(flights_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)

    reg = c.post("/api/v1/auth/register", json={
        "email": "air@trav.example", "full_name": "Air Mgr", "password": "Password123!",
        "organization_name": "SkyOps",
    })
    h = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    aid = c.post("/api/v1/flights/airlines", json={"name": "AeroNova", "iata_code": "an", "is_sandbox": True}, headers=h).json()["id"]

    dep = datetime.now(timezone.utc) + timedelta(days=7)
    c.post("/api/v1/flights", json={
        "airline_id": aid, "flight_number": "AN101", "origin_code": "del", "origin_city": "Delhi",
        "destination_code": "sin", "destination_city": "Singapore",
        "departure_at": dep.isoformat(), "arrival_at": (dep + timedelta(hours=5)).isoformat(),
        "duration_minutes": 300, "fare_price": 420.0, "is_sandbox": True,
    }, headers=h)
    c.post("/api/v1/flights", json={
        "airline_id": aid, "flight_number": "AN205", "origin_code": "DEL", "origin_city": "Delhi",
        "destination_code": "SIN", "destination_city": "Singapore",
        "departure_at": (dep + timedelta(hours=3)).isoformat(), "arrival_at": (dep + timedelta(hours=8)).isoformat(),
        "duration_minutes": 300, "fare_price": 350.0, "is_sandbox": True,
    }, headers=h)

    comp = c.get("/api/v1/flights/compare-fares?origin_code=DEL&destination_code=SIN")
    assert comp.status_code == 200
    assert comp.json()["cheapest_fare"] == 350.0
    assert len(comp.json()["options"]) == 2
