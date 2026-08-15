import os
from types import SimpleNamespace

os.environ.setdefault("JWT_SECRET", "test_secret_key")
os.environ.setdefault("JWT_ALG", "HS256")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("RABBITMQ_URL", "amqp://guest:guest@localhost:5672//")

import fakeredis.aioredis
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from jose import jwt as jose_jwt

from app.core.config import settings

FAKE_TASK_ID = "test-task-id"


def make_token(sub: str = "1", role: str = "user", exp_shift_minutes: int = 60,
               secret: str | None = None) -> str:
    """Собирает JWT так, как это сделал бы Auth Service."""
    import time

    now = int(time.time())
    payload = {
        "sub": sub,
        "role": role,
        "iat": now,
        "exp": now + exp_shift_minutes * 60,
    }
    return jose_jwt.encode(payload, secret or settings.JWT_SECRET, algorithm=settings.JWT_ALG)


@pytest.fixture
def fake_redis(monkeypatch):
    """Подменяет клиент Redis на fakeredis для всего приложения."""
    r = fakeredis.aioredis.FakeRedis(decode_responses=True)
    from app.infra import redis as redis_infra

    monkeypatch.setattr(redis_infra, "get_redis", lambda: r)
    return r


@pytest.fixture
def celery_delay_mock(monkeypatch):
    """Подменяет llm_request.delay, чтобы не публиковать задачи в RabbitMQ."""
    calls: list[dict] = []

    def fake_delay(*args, **kwargs):
        calls.append({"args": args, "kwargs": kwargs})
        return SimpleNamespace(id=FAKE_TASK_ID)

    from app.api import routes_web

    monkeypatch.setattr(routes_web, "llm_request", SimpleNamespace(delay=fake_delay))
    return calls


@pytest_asyncio.fixture
async def client(fake_redis, celery_delay_mock):
    from app.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac
