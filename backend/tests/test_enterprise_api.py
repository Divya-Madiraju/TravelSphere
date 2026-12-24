from datetime import date, timedelta
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.auth import router as auth_router
from app.api.v1.enterprise import router as ent_router
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers


def test_enterprise_corporate_policy_vouchers_groups_and_knowledge(test_db):
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(ent_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)

    reg = c.post("/api/v1/auth/register", json={"email": "corp@example.com", "full_name": "VP Travel", "password": "Password123!", "organization_name": "GlobalCorp"})
    h = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    acct = c.post("/api/v1/enterprise/corporate", json={"company_name": "Acme Tech", "account_code": "ACM-1", "policy_max_hotel_nightly": 250, "requires_approval_above": 1000}, headers=h).json()
    chk = c.post(f"/api/v1/enterprise/corporate/{acct['id']}/check-policy?hotel_nightly=320&total_amount=1400", headers=h).json()
    assert chk["compliant"] is False
    assert chk["requires_approval"] is True

    ap = c.post("/api/v1/enterprise/approvals", json={"requester_name": "Jane Doe", "amount": 1400, "reason": "Summit"}, headers=h).json()
    assert c.patch(f"/api/v1/enterprise/approvals/{ap['id']}?decision=approved", headers=h).json()["status"] == "approved"

    c.post("/api/v1/enterprise/vouchers", json={"code": "SUMMER20", "discount_value": 20, "is_percent": True, "min_booking_amount": 200}, headers=h)
    v = c.post("/api/v1/enterprise/vouchers/summer20/validate?booking_amount=500").json()
    assert v["valid"] is True
    assert v["discount_amount"] == 100.0

    c.post("/api/v1/enterprise/knowledge", json={"title": "Baggage Policy", "category": "flights", "content": "Standard allowance 23kg."}, headers=h)
    assert len(c.get("/api/v1/enterprise/knowledge?q=Baggage").json()) == 1

    assert c.post("/api/v1/enterprise/groups", json={"name": "Q3 Offsite", "organizer_name": "Ops", "destination": "Lisbon", "start_date": str(date.today()), "end_date": str(date.today() + timedelta(days=4)), "headcount": 25}, headers=h).status_code == 201
