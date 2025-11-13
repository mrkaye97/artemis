from contextlib import asynccontextmanager
from datetime import datetime
from typing import AsyncGenerator

from sqlalchemy import TIMESTAMP
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from artemis.config import settings

driver, url = settings.database_url.split("://")
engine = create_async_engine(
    driver + "+asyncpg://" + url,
    pool_size=120,
    max_overflow=40,
    pool_pre_ping=False,
    pool_use_lifo=True,
    connect_args={"server_settings": {"jit": "off"}},
)

session_factory = async_sessionmaker(
    autocommit=False, autoflush=False, bind=engine, expire_on_commit=False
)


class Base(DeclarativeBase):
    type_annotation_map = {
        datetime: TIMESTAMP(timezone=True),
    }


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    db = session_factory()
    try:
        async with db:
            yield db
    except Exception as e:
        await db.rollback()
        raise e
    finally:
        await db.close()


@asynccontextmanager
async def SessionManager() -> AsyncGenerator[AsyncSession, None]:
    db = session_factory()

    async with db:
        try:
            yield db
        except Exception as e:
            await db.rollback()
            raise e
        finally:
            await db.close()
