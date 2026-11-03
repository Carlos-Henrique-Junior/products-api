import pytest
from httpx import ASGITransport, AsyncClient

from products_api.app import app
from products_api.core.security import (
    create_access_token,
    get_password_hash,
    verify_password,
)

STATS_PATH = "/api/v1/products/stats"


@pytest.mark.asyncio
async def test_rejects_malformed_token():
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test"
    ) as client:
        response = await client.get(
            STATS_PATH, headers={"Authorization": "Bearer not-a-jwt"}
        )

        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.asyncio
async def test_rejects_valid_token_for_missing_user():
    token = create_access_token({"sub": "usuario-inexistente"})
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test"
    ) as client:
        response = await client.get(
            STATS_PATH, headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.asyncio
async def test_rejects_token_without_subject():
    token = create_access_token({"scope": "analytics"})
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test"
    ) as client:
        response = await client.get(
            STATS_PATH, headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 401


def test_password_hash_uses_argon2():
    hashed = get_password_hash("segredo-de-teste")

    assert hashed.startswith("$argon2")
    assert verify_password("segredo-de-teste", hashed)
    assert not verify_password("senha-errada", hashed)
