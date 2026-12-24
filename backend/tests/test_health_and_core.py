from fastapi.testclient import TestClient
from app.core.config import Settings
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.core.pagination import paginate
from app.main import app

client = TestClient(app)


def test_health_endpoint():
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "healthy"
    assert body["service"] == "TravelSphere"
    assert body["sandbox_adapters"]["payment"] == "sandbox"
    assert "X-Request-ID" in res.headers
    assert "X-Process-Time-Ms" in res.headers


def test_api_metadata_endpoint():
    res = client.get("/api/v1/meta")
    assert res.status_code == 200
    body = res.json()
    assert body["api_version"] == "v1"
    assert "is_sandbox" in body["data_notice"]


def test_settings_cors_and_sqlite_detection():
    s = Settings(
        CORS_ORIGINS="https://a.example.com, https://b.example.com",
        DATABASE_URL="sqlite:///./test.db",
    )
    assert s.cors_origins_list == ["https://a.example.com", "https://b.example.com"]
    assert s.is_sqlite is True

    pg = Settings(DATABASE_URL="postgresql+psycopg://u:p@localhost/db")
    assert pg.is_sqlite is False


def test_pagination_helper():
    page = paginate(["a", "b"], total=5, page=1, page_size=2)
    assert page.total == 5
    assert page.total_pages == 3
    assert page.items == ["a", "b"]


def test_domain_exceptions():
    assert NotFoundError("Booking", "TS-1").status_code == 404
    assert ConflictError("Duplicate").status_code == 409
    assert ForbiddenError().status_code == 403
