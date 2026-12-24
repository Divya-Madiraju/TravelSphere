from datetime import date, timedelta
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.auth import router as auth_router
from app.api.v1.documents import router as doc_router
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers


def test_documents_masking_expiry_visa_and_insurance(test_db):
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(doc_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)

    reg = c.post("/api/v1/auth/register", json={"email": "doc@example.com", "full_name": "Traveler", "password": "Password123!"})
    h = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    doc = c.post("/api/v1/documents", json={
        "document_type": "passport", "document_number": "P987654321", "issuing_country": "India",
        "expiry_date": str(date.today() + timedelta(days=90)),
    }, headers=h)
    assert doc.status_code == 201
    assert doc.json()["document_number_masked"] == "******4321"
    assert len(c.get("/api/v1/documents/expiring-soon?days=120", headers=h).json()) == 1

    visa = c.post("/api/v1/documents/visas", json={"applicant_name": "Traveler", "destination_country": "Japan", "visa_type": "tourist"}, headers=h)
    assert visa.status_code == 201
    ins = c.post("/api/v1/documents/insurance", json={
        "provider_name": "SafeTrip Cover", "policy_reference": "POL-8899",
        "valid_from": str(date.today()), "valid_until": str(date.today() + timedelta(days=14)),
    }, headers=h)
    assert ins.status_code == 201
