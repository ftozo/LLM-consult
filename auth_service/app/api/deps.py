from collections.abc import AsyncGenerator
from fastapi import Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import InvalidTokenError
from app.core.security import decode_token
from app.db.session import AsyncSessionLocal
from app.repositories.users import UsersRepository
from app.usecases.auth import AuthUsecase


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session


def get_users_repo(db: AsyncSession = Depends(get_db)) -> UsersRepository:
    return UsersRepository(db)


def get_auth_uc(repo: UsersRepository = Depends(get_users_repo)) -> AuthUsecase:
    return AuthUsecase(repo)


def get_current_user_id(authorization: str | None = Header(default=None)) -> int:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise InvalidTokenError("Отсутствует Bearer-токен в заголовке Authorization")
    token = authorization.split(" ", 1)[1].strip()
    payload = decode_token(token)
    sub = payload.get("sub")
    if not sub:
        raise InvalidTokenError("В токене отсутствует поле sub")
    try:
        return int(sub)
    except (TypeError, ValueError) as exc:
        raise InvalidTokenError("Поле sub имеет неверный формат") from exc
