from fastapi.testclient import TestClient
from app.main import app
from app.core.database import get_db
from app.models.finance import Commission, Expense
from app.seeds.run_seed import seed_database


def test_finance_ops_workflows(test_db):
    seed_database(test_db)
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)
    login = c.post("/api/v1/auth/login", json={"email": "admin@travelsphere.demo", "password": "DemoAdmin123!"})
    h = {"Authorization": f"Bearer {login.json()['access_token']}"}

    comm = test_db.query(Commission).first()
    assert c.patch(f"/api/v1/finance-ops/commissions/{comm.id}/mark-paid", headers=h).json()["is_paid"] is True

    exp = test_db.query(Expense).first()
    assert c.patch(f"/api/v1/finance-ops/expenses/{exp.id}/status?new_status=paid", headers=h).json()["status"] == "paid"

    assert c.get("/api/v1/finance-ops/settlements", headers=h).status_code == 200
    app.dependency_overrides.clear()
