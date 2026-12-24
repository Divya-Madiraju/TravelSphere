from datetime import datetime, timedelta, timezone
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.auth import router as auth_router
from app.api.v1.transport import router as transport_router
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers


def test_ground_transport_fleet_maintenance_and_transfer(test_db):
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(transport_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)

    reg = c.post("/api/v1/auth/register", json={
        "email": "fleet@trav.example", "full_name": "Fleet Mgr", "password": "Password123!",
        "organization_name": "MetroTransfers",
    })
    h = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    pid = c.post("/api/v1/transport/providers", json={
        "name": "Swift Airport Cars", "service_type": "airport_transfer", "city": "Paris", "country": "France", "is_sandbox": True,
    }, headers=h).json()["id"]
    vid = c.post("/api/v1/transport/vehicles", json={
        "provider_id": pid, "registration_no": "FR-99-AA", "vehicle_type": "suv", "make_model": "Mercedes EQV", "capacity": 6,
    }, headers=h).json()["id"]
    did = c.post("/api/v1/transport/drivers", json={
        "provider_id": pid, "full_name": "Jean Luc", "license_number": "DL-883", "phone": "+33-555-0101",
    }, headers=h).json()["id"]

    mnt = c.post(f"/api/v1/transport/vehicles/{vid}/maintenance", json={
        "service_date": datetime.now(timezone.utc).isoformat(), "service_type": "Brake check", "cost": 180.0,
    }, headers=h)
    assert mnt.status_code == 201

    tr = c.post("/api/v1/transport/transfers", json={
        "provider_id": pid, "vehicle_id": vid, "driver_id": did,
        "pickup_location": "CDG Terminal 2E", "dropoff_location": "Le Marais Hotel",
        "pickup_at": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
        "passengers": 4, "price": 95.0, "is_sandbox": True,
    }, headers=h)
    assert tr.status_code == 201
    assert len(c.get("/api/v1/transport/transfers").json()) == 1
