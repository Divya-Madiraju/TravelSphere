from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.auth import router as auth_router
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers
from app.core.security import compute_totp


def _build_auth_app(test_db):
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: test_db
    return TestClient(app)


def test_register_login_refresh_and_me(test_db):
    c = _build_auth_app(test_db)
    reg = c.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@travelsphere.example",
            "full_name": "Alice Carter",
            "password": "Password123!",
            "organization_name": "Carter Global Tours",
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    assert data["user"]["email"] == "alice@travelsphere.example"
    assert "org_admin" in data["user"]["roles"]
    token = data["access_token"]
    refresh = data["refresh_token"]

    me = c.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["full_name"] == "Alice Carter"

    ref = c.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert ref.status_code == 200
    assert ref.json()["access_token"] != ""

    # Reusing rotated refresh token must fail
    reuse = c.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert reuse.status_code == 401

    bad = c.post("/api/v1/auth/login", json={"email": "alice@travelsphere.example", "password": "wrong"})
    assert bad.status_code == 401


def test_cannot_self_register_super_admin(test_db):
    c = _build_auth_app(test_db)
    res = c.post(
        "/api/v1/auth/register",
        json={
            "email": "hacker@example.com",
            "full_name": "Bad Actor",
            "password": "Password123!",
            "role": "super_admin",
        },
    )
    assert res.status_code == 403


def test_mfa_setup_verify_and_login_enforcement(test_db):
    c = _build_auth_app(test_db)
    reg = c.post(
        "/api/v1/auth/register",
        json={"email": "mfa@example.com", "full_name": "MFA User", "password": "Password123!"},
    )
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    setup = c.post("/api/v1/auth/mfa/setup", headers=headers)
    assert setup.status_code == 200
    secret = setup.json()["secret"]
    code = compute_totp(secret)

    ver = c.post("/api/v1/auth/mfa/verify", json={"code": code}, headers=headers)
    assert ver.status_code == 200
    assert ver.json()["mfa_enabled"] is True

    no_mfa = c.post("/api/v1/auth/login", json={"email": "mfa@example.com", "password": "Password123!"})
    assert no_mfa.status_code == 401

    ok_mfa = c.post(
        "/api/v1/auth/login",
        json={"email": "mfa@example.com", "password": "Password123!", "totp_code": compute_totp(secret)},
    )
    assert ok_mfa.status_code == 200
