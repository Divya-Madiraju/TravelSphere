from fastapi.testclient import TestClient
from app.main import app


def test_weather_and_geocode_adapters_require_auth():
    c = TestClient(app)
    assert c.get("/api/v1/system/weather?city=Tokyo").status_code == 401
    assert c.get("/api/v1/system/geocode?place=Paris").status_code == 401
