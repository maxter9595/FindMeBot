# --- Builder stage: install dependencies (psycopg2-binary needs no build toolchain) ---
FROM python:3.10-slim AS builder

RUN pip install --no-cache-dir poetry

WORKDIR /app

COPY pyproject.toml poetry.lock README.md ./

RUN poetry config virtualenvs.in-project true \
    && poetry install --no-root --without dev --no-interaction --no-ansi

# --- Runtime stage: minimal, non-root ---
FROM python:3.10-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    postgresql-client \
    procps \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 appuser

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv
COPY . .

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH=/app

USER appuser

CMD ["python", "main.py"]
