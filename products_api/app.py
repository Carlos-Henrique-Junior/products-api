from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from products_api.routers import auth, products
from products_api.web import routes as web

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="Products Management API")

app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(
    products.router, prefix="/api/v1/products", tags=["Products"]
)

# Interface HTML. A API JSON acima não muda: o painel vive em /painel e o
# login em /login, sem sombrear nenhuma rota existente.
app.mount(
    "/static",
    StaticFiles(directory=str(BASE_DIR / "web" / "static")),
    name="static",
)
app.include_router(web.router)


@app.get("/health_check", tags=["Health"])
async def health_check() -> dict[str, str]:
    return {"status": "ok"}
