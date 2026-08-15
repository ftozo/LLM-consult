import pytest
from jose import jwt
from app.core.config import settings
from app.core.exceptions import InvalidTokenError, TokenExpiredError
from app.core.security import (
    create_access_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_hash_password_is_not_plaintext():
    hashed = hash_password("secret123")
    assert hashed != "secret123"
    assert hashed.startswith("$2")  # bcrypt


def test_verify_password_ok():
    hashed = hash_password("secret123")
    assert verify_password("secret123", hashed) is True


def test_verify_password_wrong():
    hashed = hash_password("secret123")
    assert verify_password("wrong_password", hashed) is False


def test_create_access_token_contains_required_claims():
    token = create_access_token(sub="42", role="user")
    payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALG])
    assert payload["sub"] == "42"
    assert payload["role"] == "user"
    assert "iat" in payload
    assert "exp" in payload
    assert payload["exp"] > payload["iat"]


def test_decode_token_roundtrip():
    token = create_access_token(sub="7", role="admin")
    payload = decode_token(token)
    assert payload["sub"] == "7"
    assert payload["role"] == "admin"


def test_decode_expired_token_raises():
    token = create_access_token(sub="1", role="user", expires_minutes=-5)
    with pytest.raises(TokenExpiredError):
        decode_token(token)


def test_decode_tampered_token_raises():
    token = create_access_token(sub="1", role="user")
    tampered = token[:-3] + ("aaa" if not token.endswith("aaa") else "bbb")
    with pytest.raises(InvalidTokenError):
        decode_token(tampered)


def test_decode_token_wrong_secret_raises():
    foreign = jwt.encode({"sub": "1", "role": "user"}, "another_secret", algorithm=settings.JWT_ALG)
    with pytest.raises(InvalidTokenError):
        decode_token(foreign)
