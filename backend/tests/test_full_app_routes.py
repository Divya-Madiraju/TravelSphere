from fastapi.testclient import TestClient
from app.main import app


def test_full_app_mounts_all_enterprise_routes():
    c = TestClient(app)
    schema = c.get("/openapi.json").json()
    paths = set(schema["paths"].keys())
    expected_prefixes = [
        "/api/v1/auth/login",
        "/api/v1/organizations/agencies",
        "/api/v1/destinations",
        "/api/v1/hotels",
        "/api/v1/hotel-analytics/portfolio",
        "/api/v1/flights",
        "/api/v1/transport/providers",
        "/api/v1/tours",
        "/api/v1/bookings",
        "/api/v1/itineraries",
        "/api/v1/crm/customers",
        "/api/v1/suppliers",
        "/api/v1/finance/summary",
        "/api/v1/documents",
        "/api/v1/employees",
        "/api/v1/enterprise/corporate",
        "/api/v1/analytics/executive",
        "/api/v1/reports/export",
        "/api/v1/ml/forecast/demand",
        "/api/v1/automation/workflows",
        "/api/v1/system/audit-logs",
    ]
    for p in expected_prefixes:
        assert p in paths, f"Missing expected API path: {p}"
