import os

os.environ["SQLITE_PATH"] = "./test_auth.db"
os.environ.setdefault("JWT_SECRET", "test_secret_key")
os.environ.setdefault("ACCESS_TOKEN_EXPIRE_MINUTES", "60")

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from app.db.base import Base
from app.db.session import engine
from app.main import app


@pytest_asyncio.fixture
async def client():
    """HTTP-клиент поверх ASGI-приложения с чистой БД на каждый тест."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac
