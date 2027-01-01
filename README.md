# FindMeBot — чат-бот VK для поиска «второй половинки»

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE.txt)
[![CI](https://github.com/maxter9595/FindMeBot/actions/workflows/ci.yml/badge.svg)](https://github.com/maxter9595/FindMeBot/actions/workflows/ci.yml)

FindMeBot — чат-бот ВКонтакте для знакомств. Пользователь заполняет анкету
и критерии поиска, бот подбирает кандидатов через VK API, показывает карточки профилей
и позволяет сохранять их в избранное или чёрный список. Работает на VK Long Poll API.

## Стек

| Слой | Технологии |
|---|---|
| Язык | Python 3.10–3.12 |
| VK API | [vk-api](https://pypi.org/project/vk-api/) (`vk_api`), Long Poll, keyboard |
| БД | PostgreSQL, [SQLAlchemy](https://www.sqlalchemy.org/) 2.0, `SQLAlchemy-Utils`, `psycopg2-binary` |
| Миграции | [Alembic](https://alembic.sqlalchemy.org/) |
| Метрики | [prometheus-client](https://pypi.org/project/prometheus-client/) |
| Зависимости | [Poetry](https://python-poetry.org/) |
| Тесты | pytest, pytest-cov (покрытие ≥ 80%), pytest-mock, requests-mock |
| Качество | ruff (линтер), mypy (strict), bandit, pip-audit |

## Архитектура

Слоистая архитектура: точка входа и роутинг (`app/`), доменные сущности без I/O (`core/`),
внешний VK-сервис (`services/vk/`), доступ к БД (`infra/db/`) и миграции (`migrations/`).

```mermaid
flowchart TD
    VK[VK Long Poll API] -->|событие| APP["app/bot.py — VKBot"]
    APP --> CORE["core/entities.py — User, Criteria, Card"]
    APP --> VKAPI["services/vk — VKService"]
    APP --> REPO[infra/db/repository.py]
    REPO --> DB[(PostgreSQL)]
    VKAPI --> VK
    MIG["migrations/ — Alembic"] --> DB
    APP -->|messages.send| VK
```

Основной флоу обработки сообщения:

```mermaid
sequenceDiagram
    participant VK as VK API
    participant BOT as app/bot.py — VKBot
    participant CORE as core/entities
    participant VKAPI as services/vk — VKService
    participant DB as infra/db — Repository + PostgreSQL

    VK->>BOT: LongPoll event (message)
    BOT->>CORE: User / Criteria / Card
    BOT->>VKAPI: users.search / users.get / photos.get
    VKAPI-->>BOT: результат
    BOT->>DB: add_user / save_criteria / add_favorites
    DB-->>BOT: данные
    BOT->>VK: messages.send (ответ)
```

### Слои

- **`app/`** — точка входа (`main.py` — composition root), конфигурация (`config.py`), роутинг и диалоговая логика (`bot.py`, класс `VKBot`).
- **`core/`** — доменные сущности (`entities.py`: `User`, `Criteria`, `Card`) без I/O.
- **`services/vk/`** — интеграция с VK API (`vk_service.py` — timeout/retry/rate-limit), тексты и клавиатуры (`texts.py`), `result.py`.
- **`infra/db/`** — модели (`models.py`), `session_scope` и engine (`session.py`), `repository.py`, bootstrap (`check_db.py`).
- **`infra/logging.py`** — структурированное JSON-логирование с `correlation_id`.
- **`infra/metrics.py`** — метрики Prometheus.
- **`migrations/`** — миграции Alembic.

## Структура проекта

```text
FindMeBot/
├── app/                  # точка входа, конфиг, VKBot (роутинг)
│   ├── main.py           # composition root
│   ├── config.py         # Settings, build_database_url
│   └── bot.py            # VKBot (event loop + диалоги)
├── core/
│   └── entities.py       # User, Criteria, Card
├── services/
│   └── vk/
│       ├── vk_service.py # VK API (timeout/retry/rate-limit)
│       ├── texts.py      # сообщения и клавиатуры
│       └── result.py     # Result
├── infra/
│   ├── db/
│   │   ├── models.py     # SQLAlchemy-модели (Base)
│   │   ├── session.py    # session_scope + engine
│   │   ├── repository.py # Repository (CRUD)
│   │   └── check_db.py   # bootstrap (сидирование)
│   ├── logging.py        # JSON-логирование + correlation_id
│   └── metrics.py        # Prometheus-метрики
├── migrations/           # Alembic
├── docker/               # prometheus.yml + grafana provisioning
├── tests/                # unit + интеграционные тесты
├── main.py               # entry-point shim
├── pyproject.toml        # Poetry + mypy/ruff/pytest/bandit
├── .pre-commit-config.yaml
├── Dockerfile            # multi-stage, non-root
└── docker-compose.yml
```

## Быстрый старт

### Локально (Poetry)

```bash
poetry install
cp .env_example .env      # заполните VK_GROUP_TOKEN, VK_USER_TOKEN и DB_*
poetry run alembic upgrade head
poetry run python main.py
```

Требуется PostgreSQL (по умолчанию `localhost:5432`).

### Docker Compose

```bash
docker compose up --build -d
```

Поднимает `db` (PostgreSQL), `migrate` (Alembic, one-shot), `app` (бот + `/metrics`),
`pgadmin`, `prometheus`, `grafana`.

## Тесты

```bash
poetry run pytest -q                  # 81 passed + 1 skipped, покрытие 81.70% (порог 80%)
poetry run pytest -m integration --no-cov   # интеграционный тест (реальный PostgreSQL)
```

Интеграционный тест (`tests/test_integration_db.py`) помечен `@pytest.mark.integration`
и автоматически пропускается, если PostgreSQL недоступен.

## Линтеры и типизация

```bash
poetry run ruff check .
poetry run mypy app core services infra
```

- **ruff** — линтер (правила `E4/E7/E9/F`, line-length 120).
- **mypy** — strict (`disallow_untyped_defs`, `no_implicit_optional`), блокирующий в CI.
- **pre-commit** — хуки ruff + mypy (`.pre-commit-config.yaml`).

## Pre-commit

```bash
poetry run pre-commit install             # установить git-хук (однократно)
poetry run pre-commit run --all-files     # прогнать все хуки
```

Хуки: **ruff** (`check --fix`) и **mypy** (strict). Хуки используют инструменты из venv,
поэтому запускайте pre-commit через `poetry run`.

## Логирование

Структурированные JSON-логи с `correlation_id` (через `contextvars`):

```json
{"ts": "...", "level": "INFO", "logger": "app.bot", "message": "Bot is running...", "correlation_id": "123:456"}
```

`correlation_id` выставляется на каждое входящее событие (`user_id:message_id`) и
пробрасывается через все вызовы VK API и БД.

## Observability (Prometheus + Grafana)

Бот экспонирует метрики на `:8001/metrics` (HTTP-сервер в фоновом потоке).

Метрики: `bot_events_total`, `vk_requests_total`, `vk_request_duration_seconds`, `active_users`.

- **Prometheus**: `http://localhost:9090` (scrape `app:8001`, target `findmebot`).
- **Grafana**: `http://localhost:3000` (логин `admin`/`admin`), дашборд «FindMeBot».

```bash
docker compose up -d prometheus grafana
```

## Миграции (Alembic)

```bash
poetry run alembic upgrade head                 # применить миграции
poetry run alembic revision --autogenerate -m "описание"  # создать миграцию
poetry run alembic downgrade -1                 # откатить
```

При первом переходе с `create_all` на существующей БД — `poetry run alembic stamp head`.

## Docker

- **multi-stage** сборка (builder → runtime);
- **non-root** пользователь `appuser` (uid 10001);
- **healthcheck** у сервиса `app`;
- `psycopg2-binary` (без компиляции, готовый wheel).

## CI/CD

GitHub Actions (`.github/workflows/ci.yml`): линт (ruff), типизация (mypy, blocking),
безопасность (bandit, pip-audit), сборка Docker-образа, миграции (Alembic) и тесты.

## Лимиты и ограничения

- **VK API rate limit** — количество запросов/сек и в сутки; обрабатывается retry (error code 6).
- **Синхронный Long Poll** — обработка событий в одном потоке; ресурсоёмкая операция
  одного пользователя замедляет остальных.
- **In-memory `users_list`** — пользователи держатся в памяти, состояние не масштабируется
  и теряется при рестарте (перечитывается из БД).
- **`except Exception`** — в `app/bot.py` оставлен осознанно (устойчивость бота к любому
  событию), с комментариями.
- **`psycopg2-binary`** — осознанный выбор для pet-проекта (быстрее сборка).
- **`.git` ~218 MB** — в истории остались старые гифки `Demo/` (история не переписана,
  `filter-repo` не выполнялся).

## License

[MIT](LICENSE.txt) © Maxim Terletskii
