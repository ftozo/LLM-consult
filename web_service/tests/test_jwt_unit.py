import pytest
from fastapi import Request
from app.core.jwt import TokenExpired, TokenInvalid, verify_token
from app.main import CLIENT_COOKIE_NAME, get_or_create_client_id
from tests.conftest import make_token


def _make_request(cookie: str | None = None) -> Request:
    headers = []
    if cookie:
        headers.append((b"cookie", f"{CLIENT_COOKIE_NAME}={cookie}".encode()))
    scope = {"type": "http", "method": "GET", "path": "/", "headers": headers, "query_string": b""}
    return Request(scope)


def test_verify_token_valid():
    payload = verify_token(make_token(sub="42", role="user"))
    assert payload["sub"] == "42"
    assert payload["role"] == "user"
    assert "exp" in payload


def test_verify_token_expired():
    with pytest.raises(TokenExpired):
        verify_token(make_token(exp_shift_minutes=-5))


def test_verify_token_wrong_signature():
    with pytest.raises(TokenInvalid):
        verify_token(make_token(secret="another_secret"))


def test_verify_token_garbage():
    with pytest.raises(TokenInvalid):
        verify_token("not.a.jwt")


def test_verify_token_without_sub():
    import time

    from jose import jwt as jose_jwt

    from app.core.config import settings

    now = int(time.time())
    token = jose_jwt.encode(
        {"role": "user", "iat": now, "exp": now + 600},
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALG,
    )
    with pytest.raises(TokenInvalid):
        verify_token(token)


def test_client_id_created_when_missing():
    client_id, created = get_or_create_client_id(_make_request())
    assert created is True
    assert len(client_id) == 32


def test_client_id_reused_from_cookie():
    client_id, created = get_or_create_client_id(_make_request(cookie="abc123"))
    assert created is False
    assert client_id == "abc123"
