# Двухсервисная система LLM-консультаций

Распределённая система из двух независимых сервисов:

- **Auth Service** (FastAPI) — регистрация, логин, выпуск JWT. Единственное место, где создаются токены и хранятся пользователи (SQLite, пароли — только bcrypt-хеши).
- **Web Service** (FastAPI + Jinja) — серверный HTML-интерфейс для запросов к LLM. Не знает ничего о пользователях и паролях: доверяет только корректно подписанному и не истёкшему JWT, выданному Auth Service.

## Архитектура

```
Пользователь ──> Auth Service (8000)  ── выпуск JWT (sub, role, iat, exp)
     │
     └──> Web Service (8001, Jinja)
             │  POST /token  → валидация JWT → Redis (jwt:<client_id>)
             │  POST /ask    → валидация JWT → Celery.delay(prompt)
             ▼
          RabbitMQ (брокер) ──> Celery worker ──> OpenRouter (LLM)
             ▲                                        │
          Redis (result backend) <────────────────────┘
             │
          GET /?task_id=... → AsyncResult → ответ модели на странице
```

Роли компонентов:

- **RabbitMQ** — брокер задач Celery: `POST /ask` публикует задачу `llm_request` в очередь.
- **Celery worker** — забирает задачу из очереди и вызывает OpenRouter через отдельный клиент (`app/services/openrouter_client.py`). LLM никогда не вызывается синхронно в веб-обработчике.
- **Redis** — хранит JWT, привязанный к клиентской сессии (cookie `client_id` → ключ `jwt:<client_id>`), и служит backend'ом результатов Celery.
- **Jinja** — серверный рендеринг `index.html` (формы токена и prompt, статусы, результат). Страница с активной задачей автообновляется через `<meta http-equiv="refresh">`.

## Запуск

1. Впишите ключ OpenRouter в `web_service/.env`:

   ```
   OPENROUTER_API_KEY=sk-or-...
   ```

2. Поднимите всё:

   ```bash
   docker compose up --build
   ```

   Контейнеры: `auth_service`, `web_service`, `celery_worker`, `redis`, `rabbitmq`.

3. Адреса:

   - Auth Service Swagger: http://localhost:8000/docs
   - Web Service (HTML): http://localhost:8001/
   - RabbitMQ Management: http://localhost:15672 (guest / guest)

## Пользовательский сценарий

1. В Swagger Auth Service: `POST /auth/register` (email в формате `surname@email.com`).
2. `POST /auth/login` → получаете `access_token`.
3. (Опционально) `GET /auth/me` с заголовком `Authorization: Bearer <token>` — проверка профиля.
4. Открываете http://localhost:8001/, вставляете JWT в форму «JWT-токен», нажимаете «Сохранить токен».
5. Вводите вопрос в форму «Вопрос к модели» и отправляете.
6. Web Service валидирует JWT из Redis, ставит задачу `llm_request` в RabbitMQ через Celery и делает redirect с `task_id`.
7. Страница автообновляется; после завершения задачи ответ модели появляется в блоке «Ответ модели».

Если токен отсутствует, истёк или подделан — сервис отказывает и предлагает получить новый JWT в Auth Service.

## Тесты

Тесты не требуют Docker, реального Redis и RabbitMQ (используются `fakeredis` и подмена `llm_request.delay`).

```bash
cd auth_service
uv sync
uv run pytest -v

cd ../web_service
uv sync
uv run pytest -v
```

Покрытие:

- **Auth Service, unit** (`tests/test_security_unit.py`): хеширование/проверка пароля, генерация JWT (sub, role, iat, exp), декодирование, истёкший и подделанный токен.
- **Auth Service, интеграционные** (`tests/test_auth_integration.py`): `register` → `login` → `me`; негативные: повторный email → 409, неверный пароль → 401, `/auth/me` без/с неверным токеном → 401.
- **Web Service, unit** (`tests/test_jwt_unit.py`): валидация JWT (подпись, exp, sub), генерация/переиспользование client_id.
- **Web Service, интеграционные + мок** (`tests/test_web_integration.py`): рендер HTML, `POST /token` сохраняет валидный JWT в (fake)Redis и отклоняет невалидный, `POST /ask` без/с истёкшим токеном отказывает, с валидным токеном — ставит задачу в Celery (мок `delay`).

## Скриншоты для отчёта

- Swagger Auth Service: register, login, `/auth/me`.
- Web Service: начальная страница, «Токен сохранён», «Запрос принят… PENDING», ответ модели.
- RabbitMQ Management (Overview/Queues): очереди Celery, publish/deliver rate, подключения web_service и celery_worker.
- Вывод `pytest` обоих сервисов.

## Структура проекта

```
auth_service/
  app/
    main.py                 # композиция приложения, exception handlers, lifespan, /health
    core/config.py          # pydantic-settings
    core/security.py        # bcrypt (passlib), create_access_token, decode_token
    core/exceptions.py      # UserAlreadyExists(409), InvalidCredentials(401), ...
    db/base.py, session.py, models.py
    schemas/auth.py, user.py
    repositories/users.py   # get_by_id / get_by_email / create
    usecases/auth.py        # register / login / me
    api/deps.py, routes_auth.py
  tests/
web_service/
  app/
    main.py                 # приложение + веб-оркестрация (client_id, Redis, AsyncResult, рендер)
    api/routes_web.py       # GET /, POST /token, POST /ask, GET /health
    core/config.py, jwt.py  # настройки; проверка JWT (без выпуска!)
    infra/redis.py, celery_app.py
    tasks/llm_tasks.py      # Celery-задача llm_request
    services/openrouter_client.py
    templates/index.html    # Jinja-шаблон
  tests/
docker-compose.yml
```


## Работа приложения

1. Auth service (Swagger)
![alt text](image.png)

2. `POST /auth/register`
![alt text](image-2.png)

3. `POST /auth/login`
![alt text](image-3.png)

4. Web service
![alt text](image-4.png)

5. Токен сохранен
![alt text](image-5.png)

6. Ответ Модели
![alt text](image-7.png)

7. RabbitMQ
![alt text](image-6.png)

8. Тесты
Auth service: 
![alt text](image-8.png)

Web service:
![alt text](image-9.png)