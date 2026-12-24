from datetime import date, timedelta
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.auth import router as auth_router
from app.api.v1.tours import router as tours_router
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers
from app.models.tour import TourSchedule


def test_tours_schedules_and_profitability(test_db):
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(tours_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)

    reg = c.post("/api/v1/auth/register", json={
        "email": "tour@trav.example", "full_name": "Tour Op", "password": "Password123!",
        "organization_name": "Summit Tours",
    })
    h = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    gid = c.post("/api/v1/tours/guides", json={"full_name": "Tenzing Sherpa", "specialty": "adventure"}, headers=h).json()["id"]
    pkg = c.post("/api/v1/tours", json={
        "title": "Alpine Ridge Explorer", "code": "ALP-07", "category": "adventure",
        "duration_days": 7, "base_price": 1200.0, "cost_per_guest": 750.0, "discount_percent": 10.0, "is_sandbox": True,
    }, headers=h)
    assert pkg.status_code == 201
    pid = pkg.json()["id"]

    start = date.today() + timedelta(days=14)
    sid = c.post(f"/api/v1/tours/{pid}/schedules", json={
        "guide_id": gid, "start_date": str(start), "end_date": str(start + timedelta(days=7)), "capacity": 10,
    }, headers=h).json()["id"]
    sched = test_db.query(TourSchedule).filter(TourSchedule.id == sid).first()
    sched.booked_count = 6
    test_db.commit()

    prof = c.get(f"/api/v1/tours/{pid}/profitability", headers=h)
    assert prof.status_code == 200
    body = prof.json()
    assert body["effective_price_per_guest"] == 1080.0
    assert body["gross_revenue"] == 6480.0
    assert body["net_profit"] == 1980.0
