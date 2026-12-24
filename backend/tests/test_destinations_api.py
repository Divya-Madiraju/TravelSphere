from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.auth import router as auth_router
from app.api.v1.destinations import router as dest_router
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers


def test_destinations_crud_attractions_and_reviews(test_db):
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(dest_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)

    reg = c.post("/api/v1/auth/register", json={
        "email": "ops@dest.example", "full_name": "Ops User", "password": "Password123!",
        "organization_name": "Globe Ops",
    })
    h = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    country = c.post("/api/v1/destinations/countries", json={"name": "Japan", "iso_code": "jp", "region": "East Asia", "currency": "JPY"}, headers=h)
    assert country.status_code == 201
    assert country.json()["iso_code"] == "JP"

    dest = c.post("/api/v1/destinations", json={
        "name": "Kyoto Heritage", "country_name": "Japan", "city_name": "Kyoto",
        "category": "cultural", "best_season": "spring", "is_featured": True, "is_sandbox": True,
    }, headers=h)
    assert dest.status_code == 201
    dest_id = dest.json()["id"]

    attr = c.post(f"/api/v1/destinations/{dest_id}/attractions", json={"name": "Fushimi Inari", "entry_fee": 0, "duration_hours": 3}, headers=h)
    assert attr.status_code == 201

    c.post(f"/api/v1/destinations/{dest_id}/reviews", json={"reviewer_name": "Sam", "rating": 5, "comment": "Unforgettable shrines!"})
    c.post(f"/api/v1/destinations/{dest_id}/reviews", json={"reviewer_name": "Lee", "rating": 4, "comment": "Great culture and food."})

    fetched = c.get(f"/api/v1/destinations/{dest_id}")
    assert fetched.json()["rating"] == 4.5
    assert len(c.get("/api/v1/destinations?q=Kyoto&featured=true").json()) == 1
