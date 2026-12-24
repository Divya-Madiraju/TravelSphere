from datetime import date, timedelta
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.auth import router as auth_router
from app.api.v1.suppliers import router as sup_router
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers


def test_suppliers_contracts_and_comparison(test_db):
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(sup_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)

    reg = c.post("/api/v1/auth/register", json={"email": "sup@example.com", "full_name": "Partner Ops", "password": "Password123!", "organization_name": "PartnerHub"})
    h = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    s1 = c.post("/api/v1/suppliers", json={"name": "Alpha Hotels", "supplier_type": "hotel", "country": "Spain", "rating": 4.9, "reliability_score": 96, "commission_rate": 14}, headers=h).json()["id"]
    c.post("/api/v1/suppliers", json={"name": "Beta Hotels", "supplier_type": "hotel", "country": "Spain", "rating": 4.0, "reliability_score": 80, "commission_rate": 8}, headers=h)
    ct = c.post("/api/v1/suppliers/contracts", json={"supplier_id": s1, "contract_code": "CTR-2026-01", "start_date": str(date.today()), "end_date": str(date.today() + timedelta(days=365)), "commission_percent": 14}, headers=h)
    assert ct.status_code == 201
    comp = c.get("/api/v1/suppliers/comparison?supplier_type=hotel", headers=h).json()
    assert comp[0]["name"] == "Alpha Hotels"
