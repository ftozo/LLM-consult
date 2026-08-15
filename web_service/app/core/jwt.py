from jose import ExpiredSignatureError, JWTError, jwt
from app.core.config import settings


class TokenError(Exception):
    """Базовая ошибка валидации токена."""


class TokenExpired(TokenError):
    """Срок действия токена истёк."""


class TokenInvalid(TokenError):
    """Токен повреждён, подделан или не содержит нужных полей."""


def verify_token(token: str) -> dict:
    """Проверяет подпись, срок действия exp и наличие sub. Возвращает payload."""
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALG])
    except ExpiredSignatureError as exc:
        raise TokenExpired("Срок действия токена истёк. Получите новый JWT в Auth Service.") from exc
    except JWTError as exc:
        raise TokenInvalid("Невалидный токен. Получите новый JWT в Auth Service.") from exc

    if not payload.get("sub"):
        raise TokenInvalid("В токене отсутствует обязательное поле sub.")
    return payload
