from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.crud import users as u
from artemis.crud.users import authenticate_user
from artemis.db.database import get_db
from artemis.services.auth import create_access_token
from artemis.types.internal.crud.auth import Token, UserRegistration

router = APIRouter(prefix="/api")


@router.post("/register", response_model=Token)
async def register(
    user_data: UserRegistration,
    db: AsyncSession = Depends(get_db),
) -> Token:
    db_user = await u.create_user(db, user_data)
    access_token = create_access_token(db_user.id)

    return Token(access_token=access_token, token_type="bearer")


@router.post("/login", response_model=Token)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: AsyncSession = Depends(get_db),
) -> Token:
    user = await authenticate_user(
        db=db,
        email=form_data.username,
        password=form_data.password,
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(user.id)

    return Token(access_token=access_token, token_type="bearer")
