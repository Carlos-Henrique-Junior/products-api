# 📦 Products Management API & BI Dashboard

![CI Status](https://github.com/Carlos-Henrique-Junior/products-api/actions/workflows/ci.yml/badge.svg)
![Python Version](https://img.shields.io/badge/python-3.12%20%7C%203.13-blue)

API de gerenciamento de inventário com autenticação JWT, persistência
assíncrona e dashboard de analytics.

## 🛠 Tecnologias

- **FastAPI + Pydantic v2** para a API HTTP e validação de dados.
- **SQLAlchemy 2 async** com PostgreSQL em produção e SQLite nos testes.
- **Alembic** como fonte única de verdade do schema.
- **JWT (`pyjwt`)** e hash de senha com **`pwdlib[argon2]`**.
- **Streamlit + Plotly** para o dashboard.
- **Poetry**, `pytest` com cobertura de branch e `ruff` para qualidade.
- **Docker Compose** e GitHub Actions.

## 🚀 Como executar

### Docker Compose (PostgreSQL 16)

```bash
cp .env.example .env
# Edite SECRET_KEY e POSTGRES_PASSWORD no .env antes de subir.
docker compose up --build -d
```

A API fica em `http://localhost:8000/docs`. O container aplica
`alembic upgrade head` antes de iniciar o Uvicorn. O Postgres é publicado
apenas em `127.0.0.1:5432`.

### Local (SQLite)

```bash
cp .env.example .env          # mantenha DATABASE_URL com SQLite
poetry install
poetry run alembic upgrade head
poetry run uvicorn products_api.app:app --reload --port 8000
```

`SECRET_KEY` é obrigatória: a aplicação não sobe sem ela, e não existe
valor padrão no código.

### Seed e dashboard

```bash
poetry run python seed.py
poetry run streamlit run dashboard.py
```

O seed é idempotente: usuário e produtos já existentes retornam `409` e
são ignorados. Acesse o dashboard em `http://localhost:8501`
(credenciais criadas pelo seed: `carlos` / `123`).

## 📚 Endpoints principais

| Método | Rota | Observação |
| --- | --- | --- |
| GET | `/health_check` | Healthcheck usado pelo container |
| POST | `/auth/signup` | `409` se o usuário já existe |
| POST | `/auth/token` | OAuth2 password flow, retorna JWT |
| GET | `/api/v1/products/` | Paginado com `limit`/`offset` |
| POST | `/api/v1/products/` | `409` se o nome já existe |
| PUT/PATCH | `/api/v1/products/{id}` | `404` se não existe, `409` em conflito |
| DELETE | `/api/v1/products/{id}` | `204`; `404` se não existe |
| GET | `/api/v1/products/stats` | Requer JWT; `401` inválido/ausente |

A listagem usa `limit` (padrão 20, máximo 100) e `offset` (padrão 0) e
devolve `products`, `total`, `limit` e `offset`. A referência completa
está em [`docs/API.md`](docs/API.md).

## 🧪 Qualidade

```bash
poetry run ruff check .
poetry run ruff format --check .
poetry run pytest --cov=products_api --cov-branch --cov-report=term-missing
poetry run alembic upgrade head
```

O CI roda lint, testes com cobertura de branch e `alembic upgrade head`
em Python 3.12 e 3.13.

## 📁 Estrutura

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

## 🔒 Segurança

- `SECRET_KEY` obrigatória via ambiente/`.env`; o `.env` não é versionado.
- Senhas armazenadas com Argon2, nunca em texto puro nem em respostas.
- Banco do Compose exposto somente no loopback.
- Em produção, use HTTPS, CORS restrito, rate limit e rotação de segredos.

---
Desenvolvido por **Carlos Henrique Junior**.
