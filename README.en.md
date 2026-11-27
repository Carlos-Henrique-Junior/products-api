# 📦 Products Management API & BI Dashboard

![CI Status](https://github.com/Carlos-Henrique-Junior/products-api/actions/workflows/ci.yml/badge.svg)
![Python Version](https://img.shields.io/badge/python-3.12%20%7C%203.13-blue)

Inventory management API with JWT authentication, asynchronous
persistence and an analytics dashboard.

## 🛠 Technologies

- **FastAPI + Pydantic v2** for the HTTP API and data validation.
- **SQLAlchemy 2 async** with PostgreSQL in production and SQLite in tests.
- **Alembic** as the single source of truth for the schema.
- **JWT (`pyjwt`)** and password hashing with **`pwdlib[argon2]`**.
- **Streamlit + Plotly** for the dashboard.
- **Poetry**, `pytest` with branch coverage and `ruff` for quality.
- **Docker Compose** and GitHub Actions.

## 🚀 How to run

### Docker Compose (PostgreSQL 16)

```bash
cp .env.example .env
# Edit SECRET_KEY and POSTGRES_PASSWORD in .env before starting.
docker compose up --build -d
```

The API is at `http://localhost:8000/docs`. The container applies
`alembic upgrade head` before starting Uvicorn. Postgres is published
only on `127.0.0.1:5432`.

### Local (SQLite)

```bash
cp .env.example .env          # keep DATABASE_URL with SQLite
poetry install
poetry run alembic upgrade head
poetry run uvicorn products_api.app:app --reload --port 8000
```

`SECRET_KEY` is mandatory: the application does not start without it, and there is
no default value in the code.

### Seed and dashboard

```bash
poetry run python seed.py
poetry run streamlit run dashboard.py
```

The seed is idempotent: an existing user and products return `409` and
are ignored. Access the dashboard at `http://localhost:8501`
(credentials created by the seed: `carlos` / `123`).

## 📚 Main endpoints

| Method | Route | Note |
| --- | --- | --- |
| GET | `/health_check` | Healthcheck used by the container |
| POST | `/auth/signup` | `409` if the user already exists |
| POST | `/auth/token` | OAuth2 password flow, returns JWT |
| GET | `/api/v1/products/` | Paginated with `limit`/`offset` |
| POST | `/api/v1/products/` | `409` if the name already exists |
| PUT/PATCH | `/api/v1/products/{id}` | `404` if it doesn't exist, `409` on conflict |
| DELETE | `/api/v1/products/{id}` | `204`; `404` if it doesn't exist |
| GET | `/api/v1/products/stats` | Requires JWT; `401` invalid/missing |

The listing uses `limit` (default 20, maximum 100) and `offset` (default 0) and
returns `products`, `total`, `limit` and `offset`. The full reference
is in [`docs/API.md`](docs/API.md).

## 🧪 Quality

```bash
poetry run ruff check .
poetry run ruff format --check .
poetry run pytest --cov=products_api --cov-branch --cov-report=term-missing
poetry run alembic upgrade head
```

The CI runs lint, tests with branch coverage and `alembic upgrade head`
on Python 3.12 and 3.13.

## 📁 Structure

```text
products_api/
├── app.py
├── core/          # settings, database, security
├── models/        # SQLAlchemy 2
├── routers/       # auth, products
└── schemas/       # Pydantic
migrations/        # Alembic
tests/             # pytest + SQLite async
compose.yaml
Dockerfile
```

## 🔒 Security

- `SECRET_KEY` required via environment/`.env`; the `.env` file is not committed to version control.
- Passwords stored with Argon2, never in plain text or in responses.
- Compose database exposed on the loopback interface only.
- In production, use HTTPS, restricted CORS, rate limiting and secret rotation.

---
Developed by **Carlos Henrique Junior**.
