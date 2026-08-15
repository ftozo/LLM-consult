class AppError(Exception):
    status_code: int = 500
    detail: str = "Internal server error"

    def __init__(self, detail: str | None = None) -> None:
        if detail is not None:
            self.detail = detail
        super().__init__(self.detail)


class UserAlreadyExistsError(AppError):
    status_code = 409
    detail = "Пользователь с таким email уже существует"


class InvalidCredentialsError(AppError):
    status_code = 401
    detail = "Неверный email или пароль"


class InvalidTokenError(AppError):
    status_code = 401
    detail = "Невалидный токен"


class TokenExpiredError(AppError):
    status_code = 401
    detail = "Срок действия токена истёк"


class UserNotFoundError(AppError):
    status_code = 404
    detail = "Пользователь не найден"


class PermissionDeniedError(AppError):
    status_code = 403
    detail = "Доступ запрещён"
