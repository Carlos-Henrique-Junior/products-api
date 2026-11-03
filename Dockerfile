FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    POETRY_VERSION=2.5.1 \
    POETRY_VIRTUALENVS_CREATE=false

WORKDIR /app

RUN pip install --no-cache-dir "poetry==${POETRY_VERSION}"

# Dependências primeiro: o cache só é invalidado quando o lock muda.
COPY pyproject.toml poetry.lock README.md ./
RUN poetry check --lock \
    && poetry install --no-root --only main --no-interaction --no-ansi

# Código e migrações por último.
COPY products_api ./products_api
COPY migrations ./migrations
COPY alembic.ini ./

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health_check', timeout=3)"

CMD ["sh", "-c", "alembic upgrade head && exec uvicorn products_api.app:app --host 0.0.0.0 --port 8000"]
