from fastapi.testclient import TestClient
from app.core.database import get_db
from app.main import app


def test_security_headers_and_sql_injection_safety(test_db):
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)
    res = c.get("/health")
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "SAMEORIGIN"
    assert res.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"

    # Parameterized SQLAlchemy queries must safely treat SQLi payloads as literal strings
    sqli = "' OR '1'='1' --"
    q_res = c.get(f"/api/v1/destinations?q={sqli}")
    assert q_res.status_code == 200
    assert q_res.json() == []
    app.dependency_overrides.clear()
