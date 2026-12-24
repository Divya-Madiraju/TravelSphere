from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.auth import router as auth_router
from app.api.v1.finance import router as fin_router
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers
from app.models.finance import Payment
from app.seeds.run_seed import seed_database


def test_refund_cannot_exceed_original_payment(test_db):
    seed_database(test_db)
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(fin_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)

    login = c.post("/api/v1/auth/login", json={"email": "admin@travelsphere.demo", "password": "DemoAdmin123!"})
    h = {"Authorization": f"Bearer {login.json()['access_token']}"}
    pay = test_db.query(Payment).first()
    res = c.post("/api/v1/finance/refunds", json={"payment_id": pay.id, "amount": pay.amount + 500.0, "reason": "Over-refund attempt"}, headers=h)
    assert res.status_code == 422
