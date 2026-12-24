from fastapi.testclient import TestClient
from app.main import app
from app.core.database import get_db
from app.seeds.run_seed import seed_database


def test_admin_pages_backing_endpoints_respond(test_db):
    seed_database(test_db)
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)
    login = c.post("/api/v1/auth/login", json={"email": "admin@travelsphere.demo", "password": "DemoAdmin123!"})
    h = {"Authorization": f"Bearer {login.json()['access_token']}"}

    for ep in [
        "/api/v1/organizations/current",
        "/api/v1/organizations/agencies",
        "/api/v1/organizations/branches",
        "/api/v1/destinations",
        "/api/v1/hotels",
        "/api/v1/hotel-analytics/portfolio",
        "/api/v1/flights",
        "/api/v1/transport/providers",
        "/api/v1/transport/transfers",
        "/api/v1/tours",
        "/api/v1/bookings",
        "/api/v1/crm/customers",
        "/api/v1/crm/inquiries",
        "/api/v1/crm/tickets",
        "/api/v1/suppliers/comparison",
        "/api/v1/suppliers/contracts",
        "/api/v1/finance/summary",
        "/api/v1/finance/payments",
        "/api/v1/finance/invoices",
        "/api/v1/finance/expenses",
        "/api/v1/documents",
        "/api/v1/documents/visas",
        "/api/v1/employees",
        "/api/v1/employees/leaves",
        "/api/v1/employees/tasks",
        "/api/v1/enterprise/corporate",
        "/api/v1/enterprise/approvals",
        "/api/v1/enterprise/groups",
        "/api/v1/enterprise/campaigns",
        "/api/v1/enterprise/vouchers",
        "/api/v1/enterprise/franchises",
        "/api/v1/enterprise/budgets",
        "/api/v1/enterprise/compliance",
        "/api/v1/analytics/executive",
        "/api/v1/analytics/agents",
        "/api/v1/analytics/tours",
        "/api/v1/analytics/financial",
        "/api/v1/ml/forecast/demand",
        "/api/v1/ml/forecast/revenue",
        "/api/v1/ml/pricing/recommendations",
        "/api/v1/ml/churn-and-clv",
        "/api/v1/ml/fraud-alerts",
        "/api/v1/ml/sentiment",
        "/api/v1/ml/destination-intelligence",
        "/api/v1/automation/workflows",
        "/api/v1/automation/runs",
        "/api/v1/automation/notifications",
        "/api/v1/system/audit-logs",
    ]:
        r = c.get(ep, headers=h)
        assert r.status_code == 200, f"Endpoint {ep} returned {r.status_code}: {r.text}"
    app.dependency_overrides.clear()
