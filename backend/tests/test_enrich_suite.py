from fastapi.testclient import TestClient
from app.main import app
from app.core.database import get_db
from app.seeds.run_seed import seed_database


def test_vouchers_moderation_frontdesk_and_extended_bi(test_db):
    seed_database(test_db)
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)
    login = c.post("/api/v1/auth/login", json={"email": "admin@travelsphere.demo", "password": "DemoAdmin123!"})
    h = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Voucher redemption
    red = c.post("/api/v1/voucher-redemptions/WELCOME15/redeem?booking_amount=1000", headers=h)
    assert red.status_code == 200
    assert red.json()["discount_amount"] == 150.0

    # Moderation
    revs = c.get("/api/v1/moderation/reviews", headers=h).json()
    assert len(revs) >= 1
    first = revs[0]
    mod = c.patch(f"/api/v1/moderation/reviews/{first['entity']}/{first['id']}?new_status=approved", headers=h)
    assert mod.status_code == 200

    # Hotel frontdesk check-in / check-out
    hotels = c.get("/api/v1/hotels", headers=h).json()
    hid = hotels[0]["id"]
    rooms = c.get(f"/api/v1/hotels/{hid}/rooms", headers=h).json()
    rid = rooms[0]["id"]
    assert c.post(f"/api/v1/hotel-frontdesk/{hid}/rooms/{rid}/check-in", headers=h).json()["occupancy_status"] == "occupied"
    co = c.post(f"/api/v1/hotel-frontdesk/{hid}/rooms/{rid}/check-out", headers=h).json()
    assert co["housekeeping_status"] == "dirty"
    assert co["turnover_task_id"]
    assert c.get(f"/api/v1/hotel-frontdesk/{hid}/room-summary", headers=h).json()["total_rooms"] >= 1

    # Extended BI endpoints
    for ep in [
        "/api/v1/bi-extended/branches",
        "/api/v1/bi-extended/market-research",
        "/api/v1/bi-extended/tour-capacity",
        "/api/v1/bi-extended/flight-load-factor",
        "/api/v1/bi-extended/transport-maintenance-cost",
        "/api/v1/bi-extended/corporate-summary",
        "/api/v1/bi-extended/loyalty-summary",
        "/api/v1/bi-extended/hr-summary",
        "/api/v1/bi-extended/document-compliance-summary",
        "/api/v1/bi-extended/organization-overview",
        "/api/v1/exports-extra/crm-rfm.csv",
    ]:
        assert c.get(ep, headers=h).status_code == 200, f"Failed {ep}"
    app.dependency_overrides.clear()
