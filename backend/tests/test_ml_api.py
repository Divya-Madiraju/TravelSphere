from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.auth import router as auth_router
from app.api.v1.ml import router as ml_router
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers


def test_ml_api_endpoints(test_db):
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(ml_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)

    reg = c.post("/api/v1/auth/register", json={"email": "ml@example.com", "full_name": "Data Lead", "password": "Password123!", "organization_name": "ML Travels"})
    h = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    assert c.get("/api/v1/ml/forecast/demand", headers=h).status_code == 200
    assert c.get("/api/v1/ml/forecast/revenue", headers=h).status_code == 200
    assert c.get("/api/v1/ml/recommendations?interests=beach,culture", headers=h).status_code == 200
    assert c.get("/api/v1/ml/pricing/recommendations", headers=h).status_code == 200
    assert c.get("/api/v1/ml/churn-and-clv", headers=h).status_code == 200
    assert c.get("/api/v1/ml/fraud-alerts", headers=h).status_code == 200
    assert c.get("/api/v1/ml/sentiment", headers=h).status_code == 200
    assert c.get("/api/v1/ml/destination-intelligence", headers=h).status_code == 200
