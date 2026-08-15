from urllib.parse import quote
from fastapi import APIRouter, Form, Request, Response
from fastapi.responses import RedirectResponse
from app import main as web
from app.core.config import settings
from app.core.jwt import TokenError, verify_token
from app.tasks.llm_tasks import llm_request

router = APIRouter()


def _redirect(url: str) -> RedirectResponse:
    return RedirectResponse(url=url, status_code=303)


def _error_redirect(message: str) -> RedirectResponse:
    return _redirect(f"/?error={quote(message)}")


@router.get("/")
async def home(request: Request) -> Response:
    return await web.render_home(request)


@router.post("/token")
async def post_token(request: Request, token: str = Form(...)) -> Response:
    client_id, created = web.get_or_create_client_id(request)
    token = token.strip()
    try:
        verify_token(token)
    except TokenError as exc:
        response = _error_redirect(str(exc))
    else:
        await web.save_token(client_id, token)
        response = _redirect("/?message=token_saved")
    if created:
        web.set_client_cookie(response, client_id)
    return response


@router.post("/ask")
async def post_ask(request: Request, prompt: str = Form(...)) -> Response:
    client_id, created = web.get_or_create_client_id(request)
    token = await web.read_token(client_id)

    if not token:
        response = _error_redirect(
            "Токен не найден. Получите JWT в Auth Service и сохраните его в форме слева."
        )
    else:
        try:
            verify_token(token)
        except TokenError as exc:
            response = _error_redirect(str(exc))
        else:
            task = llm_request.delay(prompt=prompt)
            response = _redirect(f"/?task_id={task.id}&message=request_accepted")

    if created:
        web.set_client_cookie(response, client_id)
    return response


@router.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": settings.APP_NAME, "env": settings.ENV}
