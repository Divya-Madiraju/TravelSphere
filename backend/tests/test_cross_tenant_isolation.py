from fastapi import Depends
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import get_db


def test_cross_tenant_isolation_across_all_domains(test_db):
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)

    r1 = c.post("/api/v1/auth/register", json={"email": "a@orga.example", "full_name": "Org A Admin", "password": "Password123!", "organization_name": "Org Alpha"})
    r2 = c.post("/api/v1/auth/register", json={"email": "b@orgb.example", "full_name": "Org B Admin", "password": "Password123!", "organization_name": "Org Beta"})
    h1 = {"Authorization": f"Bearer {r1.json()['access_token']}"}
    h2 = {"Authorization": f"Bearer {r2.json()['access_token']}"}

    # Org A creates hotel, customer, supplier, employee, corporate account, workflow, expense
    hid = c.post("/api/v1/hotels", json={"name": "Alpha Grand", "city": "Oslo", "country": "Norway"}, headers=h1).json()["id"]
    cust = c.post("/api/v1/crm/customers", json={"full_name": "Secret VIP", "email": "vip@alpha.example"}, headers=h1).json()
    sup = c.post("/api/v1/suppliers", json={"name": "Alpha Partner", "supplier_type": "hotel", "country": "Norway"}, headers=h1).json()
    c.post("/api/v1/employees", json={"full_name": "Alpha Agent", "email": "ag@alpha.example", "salary": 50000}, headers=h1)
    corp = c.post("/api/v1/enterprise/corporate", json={"company_name": "Alpha Corp", "account_code": "AC-1"}, headers=h1).json()
    wf = c.post("/api/v1/automation/workflows", json={"name": "Alpha Alert", "trigger_event": "booking_confirmed"}, headers=h1).json()
    c.post("/api/v1/finance/expenses", json={"category": "tech", "vendor": "Cloud", "amount": 999, "expense_date": "2026-12-01"}, headers=h1)

    # Org B lists must NEVER contain Org A records
    assert c.get("/api/v1/crm/customers", headers=h2).json() == []
    assert c.get("/api/v1/suppliers", headers=h2).json() == []
    assert c.get("/api/v1/employees", headers=h2).json() == []
    assert c.get("/api/v1/enterprise/corporate", headers=h2).json() == []
    assert c.get("/api/v1/automation/workflows", headers=h2).json() == []
    assert c.get("/api/v1/finance/expenses", headers=h2).json() == []

    # Org B direct mutations against Org A IDs must return 403
    assert c.post(f"/api/v1/hotels/{hid}/categories", json={"name": "Injected", "base_price": 100}, headers=h2).status_code == 403
    assert c.get(f"/api/v1/crm/customers/{cust['id']}/communications", headers=h2).status_code == 403
    assert c.post(f"/api/v1/enterprise/corporate/{corp['id']}/check-policy?total_amount=500", headers=h2).status_code == 403
    assert c.post(f"/api/v1/automation/workflows/{wf['id']}/run", headers=h2).status_code == 403
    assert c.post("/api/v1/suppliers/contracts", json={"supplier_id": sup["id"], "contract_code": "BAD", "start_date": "2026-01-01", "end_date": "2026-12-31"}, headers=h2).status_code == 403

    app.dependency_overrides.clear()
