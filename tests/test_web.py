"""Interface HTML: login por cookie, painel, formulário e fragmentos HTMX."""

import pytest
from httpx import ASGITransport, AsyncClient

from products_api.app import app

SENHA = "senha-segura-123"


async def _usuario(ac: AsyncClient, username: str = "painel") -> None:
    await ac.post(
        "/auth/signup", json={"username": username, "password": SENHA}
    )


async def _login(ac: AsyncClient, username: str = "painel") -> None:
    await _usuario(ac, username)
    response = await ac.post(
        "/login", data={"username": username, "password": SENHA}
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/painel"


def _client() -> AsyncClient:
    return AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    )


@pytest.mark.asyncio
async def test_pagina_de_login_responde():
    async with _client() as ac:
        response = await ac.get("/login")
        assert response.status_code == 200
        assert "Entrar no painel" in response.text


@pytest.mark.asyncio
async def test_login_invalido_devolve_400_com_mensagem():
    async with _client() as ac:
        await _usuario(ac)
        response = await ac.post(
            "/login", data={"username": "painel", "password": "errada"}
        )
        assert response.status_code == 400
        assert "Usuário ou senha incorretos" in response.text


@pytest.mark.asyncio
async def test_painel_sem_sessao_redireciona_para_login():
    async with _client() as ac:
        response = await ac.get("/painel")
        assert response.status_code == 303
        assert response.headers["location"] == "/login"


@pytest.mark.asyncio
async def test_login_abre_painel_e_mostra_usuario():
    async with _client() as ac:
        await _login(ac, "maria")
        response = await ac.get("/painel")
        assert response.status_code == 200
        assert "maria" in response.text
        assert "Novo produto" in response.text


@pytest.mark.asyncio
async def test_criar_produto_pelo_formulario():
    async with _client() as ac:
        await _login(ac)
        response = await ac.post(
            "/painel/produtos",
            data={
                "name": "Cadeira",
                "price": "249,90",
                "description": "Ergonômica",
            },
        )
        assert response.status_code == 303
        assert "ok=" in response.headers["location"]

        painel = await ac.get("/painel")
        assert "Cadeira" in painel.text
        assert "249,90" in painel.text


@pytest.mark.asyncio
async def test_validacao_devolve_formulario_e_nao_json():
    async with _client() as ac:
        await _login(ac)
        response = await ac.post(
            "/painel/produtos", data={"name": "", "price": "abc"}
        )
        assert response.status_code == 400
        assert "Informe o nome do produto" in response.text
        assert response.headers["content-type"].startswith("text/html")


@pytest.mark.asyncio
async def test_nome_duplicado_devolve_400():
    async with _client() as ac:
        await _login(ac)
        dados = {"name": "Único", "price": "10.00", "description": ""}
        primeira = await ac.post("/painel/produtos", data=dados)
        assert primeira.status_code == 303
        segunda = await ac.post("/painel/produtos", data=dados)
        assert segunda.status_code == 400
        assert "Já existe um produto com esse nome" in segunda.text


@pytest.mark.asyncio
async def test_fragmento_de_busca_filtra():
    async with _client() as ac:
        await _login(ac)
        for nome in ("Teclado mecânico", "Mouse simples"):
            await ac.post(
                "/painel/produtos",
                data={"name": nome, "price": "99.00", "description": ""},
            )
        response = await ac.get("/painel/produtos", params={"q": "Teclado"})
        assert response.status_code == 200
        assert "Teclado mecânico" in response.text
        assert "Mouse simples" not in response.text


@pytest.mark.asyncio
async def test_fragmento_sem_sessao_responde_401():
    async with _client() as ac:
        response = await ac.get("/painel/produtos")
        assert response.status_code == 401


@pytest.mark.asyncio
async def test_excluir_remove_a_linha():
    async with _client() as ac:
        await _login(ac)
        await ac.post(
            "/painel/produtos",
            data={"name": "Descartável", "price": "5.00", "description": ""},
        )
        painel = await ac.get("/painel")
        assert "Descartável" in painel.text

        produto_id = (
            painel.text.split("Descartável")[0]
            .split('class="mono">')[-1]
            .split("<")[0]
        )
        response = await ac.post(f"/painel/produtos/{produto_id}/excluir")
        assert response.status_code == 200
        assert "Descartável" not in response.text

        api = await ac.get("/api/v1/products/")
        nomes = [p["name"] for p in api.json()["products"]]
        assert "Descartável" not in nomes


@pytest.mark.asyncio
async def test_api_json_continua_intacta():
    async with _client() as ac:
        await _login(ac)
        response = await ac.get("/api/v1/products/")
        assert response.status_code == 200
        assert set(response.json()) == {"products", "total", "limit", "offset"}
