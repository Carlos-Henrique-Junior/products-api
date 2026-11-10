from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from loguru import logger
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from products_api.core.database import get_session
from products_api.core.security import get_current_user
from products_api.models.products import Product
from products_api.models.users import User
from products_api.schemas.products import (
    ProductListPublicSchema,
    ProductPublicSchema,
    ProductSchema,
    ProductStatsSchema,
    ProductUpdateSchema,
)

router = APIRouter()

DEFAULT_LIMIT = 20
MAX_LIMIT = 100


async def _commit_or_conflict(db: AsyncSession) -> None:
    """Commit the session, translating unique violations into HTTP 409."""
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe um produto com esse nome",
        ) from exc


# 1. ANALYTICS (Protegido para o Dashboard)
@router.get(
    "/stats",
    response_model=ProductStatsSchema,
    summary="DASHBOARD: Estatísticas",
    tags=["Analytics"],
)
async def get_products_stats(
    db: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    logger.info("Usuário {} acessando insights analíticos", user.username)
    query = select(
        func.count(Product.id),
        func.avg(Product.price),
        func.min(Product.price),
        func.max(Product.price),
    )
    result = await db.execute(query)
    count, avg, min_p, max_p = result.fetchone()
    return {
        "total_count": count or 0,
        "average_price": round(Decimal(avg or 0), 2),
        "min_price": Decimal(min_p or 0),
        "max_price": Decimal(max_p or 0),
    }


# 2. LISTAR
@router.get(
    "/", response_model=ProductListPublicSchema, summary="GET: Listar produtos"
)
async def list_products(
    db: AsyncSession = Depends(get_session),
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(0, ge=0),
):
    total = await db.scalar(select(func.count(Product.id))) or 0
    result = await db.scalars(
        select(Product).order_by(Product.id).offset(offset).limit(limit)
    )
    return {
        "products": result.all(),
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.head("/{product_id}", summary="HEAD: Verificar produto")
async def head_product(
    product_id: int, db: AsyncSession = Depends(get_session)
):
    if not await db.get(Product, product_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Produto não encontrado",
        )
    return Response(status_code=status.HTTP_200_OK)


@router.options("/", summary="OPTIONS: Métodos permitidos")
async def product_options():
    return Response(
        status_code=status.HTTP_200_OK,
        headers={"Allow": "GET, POST, OPTIONS"},
    )


# 3. CRIAR
@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    response_model=ProductPublicSchema,
    summary="POST: Criar produto",
)
async def create_product(
    product: ProductSchema,
    db: AsyncSession = Depends(get_session),
    _: User = Depends(get_current_user),
):
    db_product = Product(**product.model_dump())
    db.add(db_product)
    await _commit_or_conflict(db)
    await db.refresh(db_product)
    return db_product


# 4. ATUALIZAÇÃO TOTAL (PUT)
@router.put(
    "/{product_id}",
    response_model=ProductPublicSchema,
    summary="PUT: Atualização total",
)
async def update_product_total(
    product_id: int,
    product_data: ProductSchema,
    db: AsyncSession = Depends(get_session),
    _: User = Depends(get_current_user),
):
    product = await db.get(Product, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Produto não encontrado",
        )
    for key, value in product_data.model_dump().items():
        setattr(product, key, value)
    await _commit_or_conflict(db)
    await db.refresh(product)
    return product


# 5. ATUALIZAÇÃO PARCIAL (PATCH)
@router.patch(
    "/{product_id}",
    response_model=ProductPublicSchema,
    summary="PATCH: Atualização parcial",
)
async def partial_update_product(
    product_id: int,
    product_update: ProductUpdateSchema,
    db: AsyncSession = Depends(get_session),
    _: User = Depends(get_current_user),
):
    product = await db.get(Product, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Produto não encontrado",
        )
    update_data = product_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(product, key, value)
    await _commit_or_conflict(db)
    await db.refresh(product)
    return product


# 6. EXCLUIR (DELETE)
@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="DELETE: Excluir produto",
)
async def delete_product(
    product_id: int,
    db: AsyncSession = Depends(get_session),
    _: User = Depends(get_current_user),
):
    product = await db.get(Product, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Produto não encontrado",
        )
    await db.delete(product)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
