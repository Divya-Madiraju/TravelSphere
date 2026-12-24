from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.analytics import router as bi_router
from app.api.v1.auth import router as auth_router
from app.api.v1.reports import router as rep_router
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers


def test_executive_bi_and_csv_xlsx_pdf_exports(test_db):
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(bi_router, prefix="/api/v1")
    app.include_router(rep_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)

    reg = c.post("/api/v1/auth/register", json={"email": "bi@example.com", "full_name": "Analyst", "password": "Password123!", "organization_name": "BI Travels"})
    h = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    exec_res = c.get("/api/v1/analytics/executive", headers=h)
    assert exec_res.status_code == 200
    assert "kpis" in exec_res.json()

    assert c.get("/api/v1/reports/export?report_type=bookings&fmt=csv", headers=h).status_code == 200
    xlsx = c.get("/api/v1/reports/export?report_type=bookings&fmt=xlsx", headers=h)
    assert xlsx.status_code == 200
    assert xlsx.content[:2] == b"PK"
    pdf = c.get("/api/v1/reports/export?report_type=finance&fmt=pdf", headers=h)
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")
