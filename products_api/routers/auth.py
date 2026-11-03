from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from products_api.core.database import get_session
from products_api.core.security import (
    create_access_token,
    get_password_hash,
    verify_password,
)
from products_api.models.users import User
from products_api.schemas.auth import Token, UserCreate, UserPublic

router = APIRouter()


@router.post(
    "/signup", status_code=status.HTTP_201_CREATED, response_model=UserPublic
)
async def signup(user: UserCreate, db: AsyncSession = Depends(get_session)):
    existing = await db.scalar(
        select(User).where(User.username == user.username)
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Usuário já existe"
        )

    db_user = User(
        username=user.username,
        hashed_password=get_password_hash(user.password),
    )
    db.add(db_user)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Usuário já existe"
        ) from exc
    await db.refresh(db_user)
    return db_user


@router.post("/token", response_model=Token)
async def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_session),
):
    user = await db.scalar(
        select(User).where(User.username == form_data.username)
    )

    if not user or not verify_password(
        form_data.password, user.hashed_password
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário ou senha incorretos",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}
