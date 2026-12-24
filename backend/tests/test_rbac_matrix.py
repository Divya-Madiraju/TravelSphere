from fastapi.testclient import TestClient
from app.main import app
from app.core.database import get_db


def test_traveller_cannot_access_admin_endpoints(test_db):
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)

    reg = c.post("/api/v1/auth/register", json={"email": "trav@rbac.example", "full_name": "Solo Traveller", "password": "Password123!"})
    h = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    forbidden_gets = [
        "/api/v1/analytics/executive",
        "/api/v1/analytics/agents",
        "/api/v1/analytics/financial",
        "/api/v1/ml/forecast/demand",
        "/api/v1/ml/churn-and-clv",
        "/api/v1/ml/fraud-alerts",
        "/api/v1/crm/customers",
        "/api/v1/suppliers",
        "/api/v1/employees",
        "/api/v1/finance/expenses",
        "/api/v1/finance/summary",
        "/api/v1/enterprise/corporate",
        "/api/v1/automation/workflows",
        "/api/v1/system/audit-logs",
        "/api/v1/reports/export?report_type=bookings&fmt=csv",
    ]
    for path in forbidden_gets:
        res = c.get(path, headers=h)
        assert res.status_code == 403, f"Expected 403 for {path}, got {res.status_code}"

    # Unauthenticated calls must return 401
    assert c.get("/api/v1/bookings").status_code == 401
    assert c.get("/api/v1/auth/me").status_code == 401
    app.dependency_overrides.clear()
