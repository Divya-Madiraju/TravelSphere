from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.auth import router as auth_router
from app.api.v1.crm import router as crm_router
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers


def test_crm_customers_loyalty_inquiries_and_tickets(test_db):
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(crm_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)

    reg = c.post("/api/v1/auth/register", json={
        "email": "crm@example.com", "full_name": "CRM Lead", "password": "Password123!",
        "organization_name": "CRM Agency",
    })
    h = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    cust = c.post("/api/v1/crm/customers", json={"full_name": "Priya Nair", "email": "priya@example.com", "segment": "vip"}, headers=h)
    assert cust.status_code == 201
    cid = cust.json()["id"]

    c.post(f"/api/v1/crm/customers/{cid}/communications", json={"subject": "Summer quote", "summary": "Sent Maldives options"}, headers=h)
    assert len(c.get(f"/api/v1/crm/customers/{cid}/communications", headers=h).json()) == 1

    loy = c.post(f"/api/v1/crm/customers/{cid}/loyalty/adjust", json={"points_delta": 12000, "reason": "Annual VIP bonus"}, headers=h)
    assert loy.json()["tier"] == "platinum"

    inq = c.post("/api/v1/crm/inquiries", json={"name": "David", "email": "d@example.com", "destination": "Bali", "budget_estimate": 3000}, headers=h)
    assert inq.status_code == 201

    tk = c.post("/api/v1/crm/tickets", json={"ticket_type": "complaint", "subject": "Late pickup", "description": "Driver was 15m late"}, headers=h)
    assert tk.status_code == 201
    assert c.patch(f"/api/v1/crm/tickets/{tk.json()['id']}", json={"status": "resolved", "resolution_notes": "Issued voucher"}, headers=h).json()["status"] == "resolved"
