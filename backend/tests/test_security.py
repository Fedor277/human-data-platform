import pytest

from app.core.security import create_access_token, decode_access_token, get_password_hash, verify_password


def test_password_hash_round_trip():
    hashed = get_password_hash("StrongPassword123!")
    assert hashed != "StrongPassword123!"
    assert verify_password("StrongPassword123!", hashed)
    assert not verify_password("wrong-password", hashed)


def test_token_round_trip():
    token = create_access_token("user-123", {"scope": "demo"})
    payload = decode_access_token(token)
    assert payload["sub"] == "user-123"
    assert payload["scope"] == "demo"


def test_invalid_token_is_rejected():
    with pytest.raises(ValueError):
        decode_access_token("not-a-valid-token")
