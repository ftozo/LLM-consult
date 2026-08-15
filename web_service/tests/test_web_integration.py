from tests.conftest import FAKE_TASK_ID, make_token


async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


async def test_home_renders_html(client):
    resp = await client.get("/")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]
    assert "JWT-токен" in resp.text
    assert "Вопрос к модели" in resp.text
    assert "Токен ещё не сохранён" in resp.text
    # клиентская сессия создаётся через cookie
    assert "client_id" in resp.cookies


async def test_post_token_saves_valid_jwt(client, fake_redis):
    token = make_token()
    resp = await client.post("/token", data={"token": token})
    assert resp.status_code == 303
    assert resp.headers["location"] == "/?message=token_saved"

    # токен реально лежит в Redis под ключом клиентской сессии
    keys = await fake_redis.keys("jwt:*")
    assert len(keys) == 1
    assert await fake_redis.get(keys[0]) == token

    # на странице статус меняется
    page = await client.get("/")
    assert "Токен сохранён" in page.text


async def test_post_token_rejects_invalid_jwt(client, fake_redis):
    resp = await client.post("/token", data={"token": "broken.token.value"})
    assert resp.status_code == 303
    assert "error=" in resp.headers["location"]
    assert await fake_redis.keys("jwt:*") == []


async def test_ask_without_token_is_refused(client, celery_delay_mock):
    resp = await client.post("/ask", data={"prompt": "Привет"})
    assert resp.status_code == 303
    assert "error=" in resp.headers["location"]
    assert celery_delay_mock == []  # задача не ставилась


async def test_ask_with_expired_token_is_refused(client, celery_delay_mock):
    await client.post("/token", data={"token": make_token()})
    # подменяем токен в Redis на истёкший, имитируя протухание
    from app.infra import redis as redis_infra

    r = redis_infra.get_redis()
    keys = await r.keys("jwt:*")
    await r.set(keys[0], make_token(exp_shift_minutes=-5))

    resp = await client.post("/ask", data={"prompt": "Привет"})
    assert resp.status_code == 303
    assert "error=" in resp.headers["location"]
    assert celery_delay_mock == []


async def test_ask_with_valid_token_enqueues_celery_task(client, celery_delay_mock):
    await client.post("/token", data={"token": make_token()})
    resp = await client.post("/ask", data={"prompt": "Кто создал Python?"})
    assert resp.status_code == 303
    assert f"task_id={FAKE_TASK_ID}" in resp.headers["location"]
    assert "message=request_accepted" in resp.headers["location"]

    assert len(celery_delay_mock) == 1
    assert celery_delay_mock[0]["kwargs"]["prompt"] == "Кто создал Python?"
