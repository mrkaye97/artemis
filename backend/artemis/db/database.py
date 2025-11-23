from contextlib import asynccontextmanager
from datetime import datetime
from functools import wraps
from typing import (
    AsyncGenerator,
    Callable,
    Concatenate,
    Coroutine,
    ParamSpec,
    TypeVar,
    cast,
)

from sqlalchemy import TIMESTAMP, Connection, Transaction, event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Session

from artemis.config import settings
from artemis.db.sqlinstrumentor import SQLAlchemyInstrumentor
from artemis.telemetry.tracing import provider

driver, url = settings.database_url.get_secret_value().split("://")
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


P = ParamSpec("P")
R = TypeVar("R")
S = TypeVar("S")
Y = TypeVar("Y")


def with_query_name_otel_attr(
    func: Callable[Concatenate[AsyncSession, P], Coroutine[Y, S, R]]
) -> Callable[Concatenate[AsyncSession, P], Coroutine[Y, S, R]]:
    @wraps(func)
    async def wrapper(db: AsyncSession, *args: P.args, **kwargs: P.kwargs) -> R:
        if isinstance(db, AsyncSession):
            db.info["query_name"] = func.__name__
        try:
            return await func(db, *args, **kwargs)
        finally:
            if isinstance(db, AsyncSession):
                db.info.pop("query_name", None)

    return cast(Callable[Concatenate[AsyncSession, P], Coroutine[Y, S, R]], wrapper)


SQLAlchemyInstrumentor().instrument(engine=engine.sync_engine, tracer_provider=provider)


@event.listens_for(Session, "after_begin")
def _connection_for_session(
    session: AsyncSession, trans: Transaction, connection: Connection
) -> None:
    connection.info["session_info"] = session.info
