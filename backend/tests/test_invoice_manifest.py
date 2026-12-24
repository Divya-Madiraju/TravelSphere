from fastapi.testclient import TestClient
from app.main import app
from app.core.database import get_db
from app.models.finance import Invoice
from app.seeds.run_seed import seed_database


def test_invoice_pdf_and_booking_manifest_exports(test_db):
    seed_database(test_db)
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)
    login = c.post("/api/v1/auth/login", json={"email": "admin@travelsphere.demo", "password": "DemoAdmin123!"})
    h = {"Authorization": f"Bearer {login.json()['access_token']}"}

    inv = test_db.query(Invoice).first()
    pdf = c.get(f"/api/v1/invoice-exports/{inv.id}/pdf", headers=h)
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")

    bk_id = inv.booking_id
    csv_res = c.get(f"/api/v1/booking-manifests/{bk_id}/csv", headers=h)
    assert csv_res.status_code == 200
    assert "Passenger Name" in csv_res.text
    app.dependency_overrides.clear()
