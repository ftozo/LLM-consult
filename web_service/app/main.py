import uuid
from pathlib import Path
from celery.result import AsyncResult
from fastapi import FastAPI, Request, Response
from fastapi.templating import Jinja2Templates
from app.core.config import settings
from app.infra import redis as redis_infra
from app.infra.celery_app import celery_app

app = FastAPI(title=settings.APP_NAME)

templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

CLIENT_COOKIE_NAME = "client_id"
TOKEN_TTL_SECONDS = 60 * 60 * 24 


def get_or_create_client_id(request: Request) -> tuple[str, bool]:
    """Возвращает (client_id, created). created=True, если id сгенерирован только что."""
    client_id = request.cookies.get(CLIENT_COOKIE_NAME)
    if client_id:
        return client_id, False
    return uuid.uuid4().hex, True


def set_client_cookie(response: Response, client_id: str) -> None:
    response.set_cookie(
        CLIENT_COOKIE_NAME, client_id, httponly=True, samesite="lax", max_age=TOKEN_TTL_SECONDS
    )


def token_key(client_id: str) -> str:
    return f"jwt:{client_id}"


async def read_token(client_id: str) -> str | None:
    return await redis_infra.get_redis().get(token_key(client_id))


async def save_token(client_id: str, token: str) -> None:
    await redis_infra.get_redis().set(token_key(client_id), token, ex=TOKEN_TTL_SECONDS)


def get_task_state(task_id: str) -> tuple[str, str | None, str | None]:
    """Возвращает (status, result, error) Celery-задачи."""
    async_result = AsyncResult(task_id, app=celery_app)
    status = async_result.status
    result: str | None = None
    error: str | None = None
    if async_result.successful():
        result = str(async_result.result)
    elif async_result.failed():
        error = f"Задача завершилась с ошибкой: {async_result.result}"
    return status, result, error


async def render_home(request: Request) -> Response:
    """Собирает контекст страницы и рендерит index.html через Jinja."""
    client_id, created = get_or_create_client_id(request)
    token = await read_token(client_id)

    task_id = request.query_params.get("task_id")
    error = request.query_params.get("error")
    task_status: str | None = None
    result: str | None = None

    if task_id:
        task_status, result, task_error = get_task_state(task_id)
        if task_error and not error:
            error = task_error

    context = {
        "has_token": token is not None,
        "message": None,
        "error": error,
        "task_id": task_id,
        "task_status": task_status,
        "result": result,
    }
    response = templates.TemplateResponse(request, "index.html", context)
    if created:
        set_client_cookie(response, client_id)
    return response


from app.api.routes_web import router as web_router 

app.include_router(web_router)
