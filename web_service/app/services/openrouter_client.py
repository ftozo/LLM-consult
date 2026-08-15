import httpx
from app.core.config import settings


class OpenRouterError(RuntimeError):
    """Ошибка обращения к OpenRouter API."""


def chat_completion(messages: list[dict], temperature: float = 0.7) -> str:
    """Принимает список сообщений, возвращает строку ответа модели."""
    headers = {
        "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
        "HTTP-Referer": settings.OPENROUTER_SITE_URL,
        "X-Title": settings.OPENROUTER_APP_NAME,
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.OPENROUTER_MODEL,
        "messages": messages,
        "temperature": temperature,
    }

    try:
        with httpx.Client(base_url=settings.OPENROUTER_BASE_URL, timeout=120.0) as client:
            response = client.post("/chat/completions", json=payload, headers=headers)
    except httpx.HTTPError as exc:
        raise OpenRouterError(f"Сетевая ошибка при обращении к OpenRouter: {exc}") from exc

    if response.status_code >= 400:
        raise OpenRouterError(
            f"OpenRouter вернул статус {response.status_code}: {response.text[:500]}"
        )

    data = response.json()
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise OpenRouterError(f"Неожиданный формат ответа OpenRouter: {data}") from exc
