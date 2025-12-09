from typing import overload
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.db.database import with_query_name_otel_attr
from artemis.db.models import User, UserPassword
from artemis.services.auth import (
    hash_password,
    hash_password_bcrypt,
    verify_password_bcrypt,
)
from artemis.types.internal.crud.auth import UserRegistration
from artemis.types.internal.crud.users import User as UserSchema
from artemis.types.internal.crud.users import UserUpdate


@overload
def parse_user(db_user: User) -> UserSchema:
    ...


@overload
def parse_user(db_user: None) -> None:
    ...


def parse_user(db_user: User | None) -> UserSchema | None:
    if not db_user:
        return None

    return UserSchema(
        id=db_user.id,
        email=db_user.email,
        preferences__maximum_years_of_experience=db_user.preferences__maximum_years_of_experience,
        preferences__minimum_salary=db_user.preferences__minimum_salary,
        preferences__minimum_years_of_experience=db_user.preferences__minimum_years_of_experience,
        first_name=db_user.first_name,
        created_at=db_user.created_at,
    )


@with_query_name_otel_attr
async def get_user(db: AsyncSession, user_id: UUID) -> UserSchema | None:
    return parse_user(
        (await db.execute(select(User).filter(User.id == user_id))).scalar()
    )


@with_query_name_otel_attr
async def get_user_by_email(db: AsyncSession, email: str) -> UserSchema | None:
    user = await db.scalar(select(User).filter(User.email == email))

    if not user:
        return None

    return parse_user(user)


@with_query_name_otel_attr
async def create_user(db: AsyncSession, registration: UserRegistration) -> UserSchema:
    db_user = User(
        first_name=registration.first_name,
        email=registration.email,
    )

    db.add(db_user)
    await db.commit()

    db_user_password = UserPassword(
        user_id=db_user.id,
        password_hash=hash_password_bcrypt(registration.password),
        needs_rehash=False,
    )
    db.add(db_user_password)

    await db.commit()

    return parse_user(db_user)


@with_query_name_otel_attr
async def authenticate_user(
    db: AsyncSession, email: str, password: str
) -> UserSchema | None:
    pw = hash_password(password)

    maybe_user = (
        await db.execute(
            select(User, UserPassword)
            .join(UserPassword, UserPassword.user_id == User.id)
            .where(User.email == email)
        )
    ).one_or_none()

    if not maybe_user:
        return None

    user, user_password = maybe_user.t

    if user_password.password_hash == pw:
        await db.execute(
            update(UserPassword)
            .where(UserPassword.user_id == user.id)
            .values(password_hash=hash_password_bcrypt(password), needs_rehash=False)
        )
        await db.commit()
        return parse_user(user)

    if verify_password_bcrypt(password, user_password.password_hash):
        return parse_user(user)

    return None


@with_query_name_otel_attr
async def update_user(
    db: AsyncSession,
    id: UUID,
    updates: UserUpdate,
) -> UserSchema:
    _updates = updates.model_dump(exclude_unset=True)

    await db.execute(update(User).filter(User.id == id).values(**_updates))
    await db.commit()

    user = await get_user(db, user_id=id)

    if not user:
        raise ValueError(f"User with id {id} not found after update")

    return user
