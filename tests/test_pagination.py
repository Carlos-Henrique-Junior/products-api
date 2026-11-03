import pytest
from httpx import ASGITransport, AsyncClient

from products_api.app import app

PRODUCTS_PATH = "/api/v1/products/"


async def _create_products(client: AsyncClient, quantity: int) -> None:
    for index in range(quantity):
        response = await client.post(
            PRODUCTS_PATH,
            json={
                "name": f"Produto {index}",
                "price": 10.0 + index,
                "description": "item de teste",
            },
        )
        assert response.status_code == 201


@pytest.mark.asyncio
async def test_list_products_paginates_with_limit_and_offset():
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test"
    ) as client:
        await _create_products(client, 5)

        response = await client.get(
            PRODUCTS_PATH, params={"limit": 2, "offset": 1}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 5
        assert data["limit"] == 2
        assert data["offset"] == 1
        assert [item["name"] for item in data["products"]] == [
            "Produto 1",
            "Produto 2",
        ]


@pytest.mark.asyncio
async def test_list_products_uses_default_pagination():
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test"
    ) as client:
        await _create_products(client, 3)

        response = await client.get(PRODUCTS_PATH)

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 3
        assert data["limit"] == 20
        assert data["offset"] == 0
        assert len(data["products"]) == 3


@pytest.mark.parametrize(
    "params",
    [{"limit": 0}, {"limit": 101}, {"offset": -1}],
)
@pytest.mark.asyncio
async def test_list_products_rejects_invalid_pagination(params):
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test"
    ) as client:
        response = await client.get(PRODUCTS_PATH, params=params)

        assert response.status_code == 422
