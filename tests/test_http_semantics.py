import pytest
from httpx import ASGITransport, AsyncClient

from products_api.app import app

PRODUCTS_PATH = "/api/v1/products/"

async def _auth(ac: AsyncClient, username: str = "tester") -> dict:
    password = "senha-segura-123"
    await ac.post("/auth/signup", json={"username": username, "password": password})
    response = await ac.post(
        "/auth/token", data={"username": username, "password": password}
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.mark.asyncio
async def test_health_check():
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test"
    ) as client:
        response = await client.get("/health_check")

        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_signup_conflict_returns_409():
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test"
    ) as client:
        payload = {"username": "duplicado", "password": "senha-segura"}
        assert (
            await client.post("/auth/signup", json=payload)
        ).status_code == 201

        response = await client.post("/auth/signup", json=payload)

        assert response.status_code == 409
        assert response.json()["detail"] == "Usuário já existe"


@pytest.mark.asyncio
async def test_duplicate_product_name_returns_409():
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test"
    ) as client:
        headers = await _auth(client)
        payload = {
            "name": "Produto Repetido",
            "price": 99.90,
            "description": "primeiro cadastro",
        }
        assert (
            await client.post(PRODUCTS_PATH, json=payload, headers=headers)
        ).status_code == 201

        response = await client.post(PRODUCTS_PATH, json=payload, headers=headers)

        assert response.status_code == 409
        assert "nome" in response.json()["detail"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "method,path",
    [
        ("head", f"{PRODUCTS_PATH}999"),
        ("put", f"{PRODUCTS_PATH}999"),
        ("patch", f"{PRODUCTS_PATH}999"),
        ("delete", f"{PRODUCTS_PATH}999"),
    ],
)
async def test_missing_product_returns_404(method, path):
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test"
    ) as client:
        headers = await _auth(client)
        request = getattr(client, method)
        kwargs = {}
        if method == "put":
            kwargs["json"] = {
                "name": "Inexistente",
                "price": 1.0,
                "description": "nao existe",
            }
        elif method == "patch":
            kwargs["json"] = {"price": 2.0}

        response = await request(path, headers=headers, **kwargs)

        assert response.status_code == 404


@pytest.mark.asyncio
async def test_login_with_wrong_password_returns_401():
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test"
    ) as client:
        await client.post(
            "/auth/signup",
            json={"username": "carlos", "password": "senha-certa"},
        )

        response = await client.post(
            "/auth/token",
            data={"username": "carlos", "password": "senha-errada"},
        )

        assert response.status_code == 401
