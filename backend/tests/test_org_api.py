from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.auth import router as auth_router
from app.api.v1.organizations import router as org_router
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers


def _build_app(test_db):
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(org_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: test_db
    return TestClient(app)


def test_agency_branch_settings_and_tenant_isolation(test_db):
    c = _build_app(test_db)
    r1 = c.post(
        "/api/v1/auth/register",
        json={
            "email": "admin1@org1.example",
            "full_name": "Admin One",
            "password": "Password123!",
            "organization_name": "Apex Travel Group",
        },
    )
    h1 = {"Authorization": f"Bearer {r1.json()['access_token']}"}

    r2 = c.post(
        "/api/v1/auth/register",
        json={
            "email": "admin2@org2.example",
            "full_name": "Admin Two",
            "password": "Password123!",
            "organization_name": "Meridian Voyages",
        },
    )
    h2 = {"Authorization": f"Bearer {r2.json()['access_token']}"}

    ag = c.post(
        "/api/v1/organizations/agencies",
        json={"name": "Apex Leisure", "code": "APX-L", "commission_rate": 11.5},
        headers=h1,
    )
    assert ag.status_code == 201
    agency_id = ag.json()["id"]

    br = c.post(
        "/api/v1/organizations/branches",
        json={
            "agency_id": agency_id,
            "name": "Mumbai HQ",
            "code": "BOM-01",
            "city": "Mumbai",
            "country": "India",
            "is_headquarters": True,
        },
        headers=h1,
    )
    assert br.status_code == 201

    # Org 2 must NOT see Org 1 agencies or attach branches to Org 1 agency
    org2_list = c.get("/api/v1/organizations/agencies", headers=h2)
    assert org2_list.status_code == 200
    assert org2_list.json() == []

    cross = c.post(
        "/api/v1/organizations/branches",
        json={
            "agency_id": agency_id,
            "name": "Rogue Branch",
            "code": "ROG-1",
            "city": "London",
            "country": "UK",
        },
        headers=h2,
    )
    assert cross.status_code == 403

    setting = c.put(
        "/api/v1/organizations/settings",
        json={"key": "booking_prefix", "value": {"prefix": "APX"}, "description": "Ref prefix"},
        headers=h1,
    )
    assert setting.status_code == 200
    assert setting.json()["value"]["prefix"] == "APX"
