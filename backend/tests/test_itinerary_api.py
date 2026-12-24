from datetime import date, timedelta
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.auth import router as auth_router
from app.api.v1.itineraries import router as itin_router
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers


def test_itinerary_conflicts_optimize_share_and_pdf(test_db):
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(itin_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)

    reg = c.post("/api/v1/auth/register", json={"email": "itin@example.com", "full_name": "Planner", "password": "Password123!"})
    h = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    start = date.today() + timedelta(days=5)
    created = c.post("/api/v1/itineraries", json={
        "title": "Paris Long Weekend", "destinations_csv": "Paris",
        "start_date": str(start), "end_date": str(start + timedelta(days=2)), "budget_limit": 800.0,
    }, headers=h)
    assert created.status_code == 201
    iid = created.json()["id"]
    day_id = created.json()["days"][0]["id"]

    # Overlapping items with coordinates
    c.post(f"/api/v1/itineraries/{iid}/days/{day_id}/items", json={
        "title": "Eiffel Tower", "start_time": "09:00", "end_time": "11:30", "estimated_cost": 45.0,
        "latitude": 48.8584, "longitude": 2.2945,
    }, headers=h)
    c.post(f"/api/v1/itineraries/{iid}/days/{day_id}/items", json={
        "title": "Louvre Museum", "start_time": "11:00", "end_time": "13:00", "estimated_cost": 30.0,
        "latitude": 48.8606, "longitude": 2.3376,
    }, headers=h)
    c.post(f"/api/v1/itineraries/{iid}/days/{day_id}/items", json={
        "title": "Champ de Mars", "start_time": "14:00", "end_time": "15:00", "estimated_cost": 0.0,
        "latitude": 48.8556, "longitude": 2.2986,
    }, headers=h)

    conf = c.get(f"/api/v1/itineraries/{iid}/conflicts", headers=h).json()
    assert conf["has_conflicts"] is True
    assert conf["conflicts"][0]["type"] == "time_overlap"

    opt = c.post(f"/api/v1/itineraries/{iid}/days/{day_id}/optimize", headers=h).json()
    assert opt["distance_after_km"] <= opt["distance_before_km"]

    share = c.post(f"/api/v1/itineraries/{iid}/share", headers=h).json()
    assert c.get(f"/api/v1/itineraries/shared/{share['share_token']}").status_code == 200

    pdf = c.get(f"/api/v1/itineraries/{iid}/export-pdf", headers=h)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")
