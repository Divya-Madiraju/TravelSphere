from datetime import date, timedelta
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import get_db
from app.seeds.run_seed import seed_database


def test_complete_ten_step_traveller_journey(test_db):
    """End-to-end API journey matching Master Prompt QA checklist."""
    seed_database(test_db)
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)

    # 1. Register a customer
    reg = c.post("/api/v1/auth/register", json={"email": "journey@example.com", "full_name": "Alex Journey", "password": "Password123!"})
    assert reg.status_code == 201
    h = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # 2. Search travel services
    dests = c.get("/api/v1/destinations?q=Kyoto").json()
    assert len(dests) >= 1
    hotels = c.get("/api/v1/hotels?city=Kyoto").json()
    assert len(hotels) >= 1
    ci = date.today() + timedelta(days=30)
    co = ci + timedelta(days=2)
    avail = c.get(f"/api/v1/hotels/{hotels[0]['id']}/availability?check_in={ci}&check_out={co}").json()
    assert avail["available_count"] >= 1
    room = avail["rooms"][0]

    # 3. Create booking
    bk = c.post("/api/v1/bookings", json={
        "booking_type": "individual", "travel_start_date": str(ci), "travel_end_date": str(co),
        "items": [{"service_type": "hotel", "service_id": room["room_id"], "title": hotels[0]["name"], "quantity": 1, "unit_price": room["total_price"], "start_date": str(ci), "end_date": str(co), "is_sandbox": True}],
        "passengers": [{"full_name": "Alex Journey", "email": "journey@example.com"}],
    }, headers=h).json()
    bid = bk["id"]

    # 4. Complete sandbox payment
    pay = c.post("/api/v1/finance/payments/charge", json={"booking_id": bid, "amount": bk["total_amount"], "payment_token": "tok_sandbox_ok"}, headers=h)
    assert pay.status_code == 201

    # 5. Verify booking confirmation
    assert c.get(f"/api/v1/bookings/{bid}", headers=h).json()["status"] == "confirmed"

    # 6. Create an itinerary linked to booking
    itin = c.post("/api/v1/itineraries", json={"title": "Alex Kyoto Trip", "booking_id": bid, "destinations_csv": "Kyoto", "start_date": str(ci), "end_date": str(co), "budget_limit": 1500}, headers=h)
    assert itin.status_code == 201
    assert c.get(f"/api/v1/itineraries/{itin.json()['id']}/export-pdf", headers=h).content.startswith(b"%PDF")

    # 7. Modify booking
    mod = c.patch(f"/api/v1/bookings/{bid}", json={"notes": "Early check-in requested"}, headers=h)
    assert mod.json()["notes"] == "Early check-in requested"

    # 8. Cancel booking
    cancelled = c.post(f"/api/v1/bookings/{bid}/cancel", json={"reason": "Trip postponed"}, headers=h)
    assert cancelled.json()["status"] == "cancelled"

    # 9. Admin processes simulated refund
    admin_login = c.post("/api/v1/auth/login", json={"email": "admin@travelsphere.demo", "password": "DemoAdmin123!"})
    ha = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
    rf = c.post("/api/v1/finance/refunds", json={"payment_id": pay.json()["id"], "amount": bk["total_amount"], "reason": "Full refund per flexible policy"}, headers=ha)
    assert rf.status_code == 201

    # 10. Verify transaction history
    payments = c.get("/api/v1/finance/payments", headers=h).json()
    assert any(p["id"] == pay.json()["id"] for p in payments)
    app.dependency_overrides.clear()
