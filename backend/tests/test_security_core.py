import pytest
from app.core.exceptions import UnauthorizedError
from app.core.security import (
    compute_totp,
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_totp_secret,
    hash_password,
    verify_password,
    verify_totp,
)


def test_password_hash_and_verify():
    hashed = hash_password("StrongPass123!")
    assert hashed.startswith("pbkdf2_sha256$")
    assert verify_password("StrongPass123!", hashed) is True
    assert verify_password("WrongPass!", hashed) is False
    assert verify_password("StrongPass123!", "corrupted") is False


def test_jwt_access_and_refresh_roundtrip():
    token = create_access_token("user-1", organization_id="org-1", roles=["agency_admin"])
    payload = decode_token(token, expected_type="access")
    assert payload["sub"] == "user-1"
    assert payload["org"] == "org-1"
    assert "agency_admin" in payload["roles"]

    refresh = create_refresh_token("user-1", session_id="sess-9")
    r_payload = decode_token(refresh, expected_type="refresh")
    assert r_payload["sid"] == "sess-9"

    with pytest.raises(UnauthorizedError):
        decode_token(refresh, expected_type="access")


def test_totp_secret_generation_and_verification():
    secret = generate_totp_secret()
    ts = 1_700_000_000
    code = compute_totp(secret, timestamp=ts)
    assert len(code) == 6
    assert verify_totp(secret, code, timestamp=ts) is True
    assert verify_totp(secret, code, timestamp=ts + 25) is True
    assert verify_totp(secret, "000000", timestamp=ts) is False
