from fastapi import FastAPI

from products_api.routers import auth, products

app = FastAPI(title="Products Management API")

app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(
    products.router, prefix="/api/v1/products", tags=["Products"]
)


@app.get("/health_check", tags=["Health"])
async def health_check() -> dict[str, str]:
    return {"status": "ok"}
