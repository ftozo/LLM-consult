EMAIL = "zasorin@email.com"
PASSWORD = "strong_password_123"


async def register(client, email=EMAIL, password=PASSWORD):
    return await client.post("/auth/register", json={"email": email, "password": password})


async def login(client, email=EMAIL, password=PASSWORD):
    return await client.post("/auth/login", json={"email": email, "password": password})


async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


async def test_register_success(client):
    resp = await register(client)
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == EMAIL
    assert data["role"] == "user"
    assert "id" in data and "created_at" in data
    assert "password_hash" not in data
    assert "password" not in data


async def test_register_duplicate_email_returns_409(client):
    assert (await register(client)).status_code == 201
    resp = await register(client)
    assert resp.status_code == 409


async def test_login_returns_jwt(client):
    await register(client)
    resp = await login(client)
    assert resp.status_code == 200
    data = resp.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"].count(".") == 2  # header.payload.signature


async def test_login_wrong_password_returns_401(client):
    await register(client)
    resp = await login(client, password="wrong_password")
    assert resp.status_code == 401


async def test_login_unknown_user_returns_401(client):
    resp = await login(client, email="nobody@email.com")
    assert resp.status_code == 401


async def test_me_with_valid_token(client):
    await register(client)
    token = (await login(client)).json()["access_token"]
    resp = await client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["email"] == EMAIL


async def test_me_without_token_returns_401(client):
    resp = await client.get("/auth/me")
    assert resp.status_code == 401


async def test_me_with_invalid_token_returns_401(client):
    resp = await client.get("/auth/me", headers={"Authorization": "Bearer not.a.token"})
    assert resp.status_code == 401
