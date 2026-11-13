"""Painel web server-rendered sobre a API de produtos.

A API JSON continua intacta em `/api/v1/products` e `/auth`. Este módulo só
adiciona páginas HTML em `/painel`, com sessão por cookie HttpOnly.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import jwt
from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from products_api.core.database import get_session
from products_api.core.security import create_access_token, verify_password
from products_api.core.settings import settings
from products_api.models.products import Product
from products_api.models.users import User

BASE = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE / "templates"))


def _moeda(valor: object) -> str:
    """Formata número como moeda brasileira, sem símbolo."""
    numero = Decimal(str(valor or 0))
    inteiro, _, centavos = f"{numero:.2f}".partition(".")
    grupos = []
    while len(inteiro) > 3:
        grupos.insert(0, inteiro[-3:])
        inteiro = inteiro[:-3]
    grupos.insert(0, inteiro)
    return f"{'.'.join(grupos)},{centavos}"


templates.env.filters["moeda"] = _moeda

router = APIRouter(include_in_schema=False)

COOKIE_NAME = "products_session"


def _redirect(url: str) -> RedirectResponse:
    """303 para que o POST vire GET depois do redirect."""
    return RedirectResponse(url, status_code=303)


async def _user_from_cookie(request: Request, db: AsyncSession) -> User | None:
    """Resolve o usuário a partir do cookie de sessão, sem levantar erro."""
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return None
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        username = payload.get("sub")
        if not isinstance(username, str) or not username:
            return None
    except jwt.PyJWTError:
        return None
    return await db.scalar(select(User).where(User.username == username))


def _set_session(response: Response, username: str) -> None:
    token = create_access_token(data={"sub": username})
    response.set_cookie(
        COOKIE_NAME,
        token,
        httponly=True,
        samesite="lax",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


async def _stats(db: AsyncSession) -> dict[str, object]:
    row = (
        await db.execute(
            select(
                func.count(Product.id),
                func.avg(Product.price),
                func.min(Product.price),
                func.max(Product.price),
            )
        )
    ).fetchone()
    count, average, minimum, maximum = row
    return {
        "total": count or 0,
        "media": round(Decimal(average or 0), 2),
        "minimo": Decimal(minimum or 0),
        "maximo": Decimal(maximum or 0),
    }


async def _list_products(db: AsyncSession, termo: str) -> list[Product]:
    stmt = select(Product).order_by(Product.id.desc())
    if termo:
        stmt = stmt.where(Product.name.ilike(f"%{termo}%"))
    return list((await db.scalars(stmt.limit(100))).all())


# --------------------------------------------------------------------------
# Login e saída
# --------------------------------------------------------------------------


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "login.html", {"erro": None})


@router.post("/login", response_class=HTMLResponse)
async def login_submit(
    request: Request,
    username: str = Form(""),
    password: str = Form(""),
    db: AsyncSession = Depends(get_session),
) -> Response:
    user = await db.scalar(select(User).where(User.username == username))
    if not user or not verify_password(password, user.hashed_password):
        return templates.TemplateResponse(
            request,
            "login.html",
            {"erro": "Usuário ou senha incorretos.", "username": username},
            status_code=400,
        )
    response = _redirect("/painel")
    _set_session(response, user.username)
    return response


@router.post("/sair")
async def logout() -> Response:
    response = _redirect("/login")
    response.delete_cookie(COOKIE_NAME)
    return response


# --------------------------------------------------------------------------
# Painel
# --------------------------------------------------------------------------


@router.get("/", include_in_schema=False)
async def root() -> Response:
    return _redirect("/painel")


@router.get("/painel", response_class=HTMLResponse)
async def painel(
    request: Request,
    q: str = "",
    db: AsyncSession = Depends(get_session),
) -> Response:
    user = await _user_from_cookie(request, db)
    if user is None:
        return _redirect("/login")
    context = {
        "usuario": user.username,
        "produtos": await _list_products(db, q),
        "stats": await _stats(db),
        "termo": q,
        "flash_ok": request.query_params.get("ok"),
        "flash_erro": request.query_params.get("erro"),
    }
    return templates.TemplateResponse(request, "painel.html", context)


@router.get("/painel/produtos", response_class=HTMLResponse)
async def produtos_fragmento(
    request: Request,
    q: str = "",
    db: AsyncSession = Depends(get_session),
) -> Response:
    """Fragmento da tabela para busca incremental do HTMX."""
    user = await _user_from_cookie(request, db)
    if user is None:
        return Response(status_code=401)
    return templates.TemplateResponse(
        request,
        "_tabela.html",
        {"produtos": await _list_products(db, q), "termo": q},
    )


@router.get("/painel/produtos/novo", response_class=HTMLResponse)
async def produto_novo(
    request: Request, db: AsyncSession = Depends(get_session)
) -> Response:
    user = await _user_from_cookie(request, db)
    if user is None:
        return _redirect("/login")
    return templates.TemplateResponse(
        request,
        "produto_form.html",
        {"produto": None, "erro": None, "usuario": user.username},
    )


@router.get(
    "/painel/produtos/{product_id}/editar", response_class=HTMLResponse
)
async def produto_editar(
    product_id: int,
    request: Request,
    db: AsyncSession = Depends(get_session),
) -> Response:
    user = await _user_from_cookie(request, db)
    if user is None:
        return _redirect("/login")
    produto = await db.get(Product, product_id)
    if produto is None:
        return _redirect("/painel?erro=Produto+nao+encontrado")
    return templates.TemplateResponse(
        request,
        "produto_form.html",
        {"produto": produto, "erro": None, "usuario": user.username},
    )


@router.post("/painel/produtos", response_class=HTMLResponse)
async def produto_criar(
    request: Request,
    name: str = Form(""),
    price: str = Form(""),
    description: str = Form(""),
    db: AsyncSession = Depends(get_session),
) -> Response:
    user = await _user_from_cookie(request, db)
    if user is None:
        return _redirect("/login")
    # Capturado antes do commit: depois de um rollback o ORM expira a instância
    # e ler user.username dispararia I/O fora do contexto async.
    usuario = user.username

    erro = _validar(name, price)
    if erro:
        return templates.TemplateResponse(
            request,
            "produto_form.html",
            {
                "produto": None,
                "erro": erro,
                "usuario": usuario,
                "valores": {
                    "name": name,
                    "price": price,
                    "description": description,
                },
            },
            status_code=400,
        )

    db.add(
        Product(
            name=name.strip(),
            price=Decimal(price.replace(",", ".")),
            description=description.strip() or None,
        )
    )
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        return templates.TemplateResponse(
            request,
            "produto_form.html",
            {
                "produto": None,
                "erro": "Já existe um produto com esse nome.",
                "usuario": usuario,
                "valores": {
                    "name": name,
                    "price": price,
                    "description": description,
                },
            },
            status_code=400,
        )
    return _redirect("/painel?ok=Produto+criado")


@router.post("/painel/produtos/{product_id}", response_class=HTMLResponse)
async def produto_atualizar(
    product_id: int,
    request: Request,
    name: str = Form(""),
    price: str = Form(""),
    description: str = Form(""),
    db: AsyncSession = Depends(get_session),
) -> Response:
    user = await _user_from_cookie(request, db)
    if user is None:
        return _redirect("/login")
    produto = await db.get(Product, product_id)
    if produto is None:
        return _redirect("/painel?erro=Produto+nao+encontrado")
    usuario = user.username

    erro = _validar(name, price)
    if erro:
        return templates.TemplateResponse(
            request,
            "produto_form.html",
            {"produto": produto, "erro": erro, "usuario": usuario},
            status_code=400,
        )

    produto.name = name.strip()
    produto.price = Decimal(price.replace(",", "."))
    produto.description = description.strip() or None
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        # rollback expira a instância; recarrega para o formulário poder lê-la.
        await db.refresh(produto)
        return templates.TemplateResponse(
            request,
            "produto_form.html",
            {
                "produto": produto,
                "erro": "Já existe um produto com esse nome.",
                "usuario": usuario,
            },
            status_code=400,
        )
    return _redirect("/painel?ok=Produto+atualizado")


@router.post(
    "/painel/produtos/{product_id}/excluir", response_class=HTMLResponse
)
async def produto_excluir(
    product_id: int,
    request: Request,
    q: str = "",
    db: AsyncSession = Depends(get_session),
) -> Response:
    user = await _user_from_cookie(request, db)
    if user is None:
        return Response(status_code=401)
    produto = await db.get(Product, product_id)
    if produto is not None:
        await db.delete(produto)
        await db.commit()
    return templates.TemplateResponse(
        request,
        "_tabela.html",
        {"produtos": await _list_products(db, q), "termo": q},
    )


def _validar(name: str, price: str) -> str | None:
    if not name.strip():
        return "Informe o nome do produto."
    try:
        valor = Decimal(price.replace(",", "."))
    except Exception:
        return "Preço inválido. Use apenas números, por exemplo 19.90."
    if valor <= 0:
        return "O preço precisa ser maior que zero."
    return None
