from datetime import date, timedelta
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.auth import router as auth_router
from app.api.v1.bookings import router as bookings_router
from app.api.v1.finance import router as fin_router
from app.api.v1.hotels import router as hotels_router
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers


def test_payments_refund_invoice_expense_and_pnl(test_db):
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(hotels_router, prefix="/api/v1")
    app.include_router(bookings_router, prefix="/api/v1")
    app.include_router(fin_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)

    reg = c.post("/api/v1/auth/register", json={"email": "fin@example.com", "full_name": "CFO", "password": "Password123!", "organization_name": "FinTravel"})
    h = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    hid = c.post("/api/v1/hotels", json={"name": "Vault Hotel", "city": "Zurich", "country": "Switzerland", "is_sandbox": True}, headers=h).json()["id"]
    cid = c.post(f"/api/v1/hotels/{hid}/categories", json={"name": "King", "base_price": 500.0}, headers=h).json()["id"]
    rid = c.post(f"/api/v1/hotels/{hid}/rooms", json={"category_id": cid, "room_number": "401"}, headers=h).json()["id"]

    ci = date.today() + timedelta(days=20)
    bk = c.post("/api/v1/bookings", json={
        "travel_start_date": str(ci), "travel_end_date": str(ci + timedelta(days=2)),
        "items": [{"service_type": "hotel", "service_id": rid, "title": "King", "quantity": 1, "unit_price": 1000.0, "start_date": str(ci), "end_date": str(ci + timedelta(days=2)), "is_sandbox": True}],
    }, headers=h).json()

    pay = c.post("/api/v1/finance/payments/charge", json={"booking_id": bk["id"], "amount": bk["total_amount"], "payment_token": "tok_sandbox_ok"}, headers=h)
    assert pay.status_code == 201
    assert pay.json()["is_sandbox"] is True
    assert c.get(f"/api/v1/bookings/{bk['id']}", headers=h).json()["status"] == "confirmed"
    assert len(c.get("/api/v1/finance/invoices", headers=h).json()) == 1

    c.post("/api/v1/finance/expenses", json={"category": "marketing", "vendor": "AdNet", "amount": 200.0, "expense_date": str(date.today())}, headers=h)
    c.post("/api/v1/finance/commissions", json={"booking_id": bk["id"], "recipient_name": "Agent Mia", "rate_percent": 10.0}, headers=h)
    c.post("/api/v1/finance/refunds", json={"payment_id": pay.json()["id"], "amount": 80.0, "reason": "Promo adjustment"}, headers=h)

    summary = c.get("/api/v1/finance/summary", headers=h).json()
    assert summary["gross_revenue"] == 1080.0
    assert summary["total_refunds"] == 80.0
    assert summary["net_revenue"] == 1000.0
    assert summary["total_expenses"] == 200.0
    assert summary["total_commissions"] == 108.0
    assert summary["net_profit"] == 692.0
