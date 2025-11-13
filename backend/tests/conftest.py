import os
import time
from dataclasses import dataclass
from types import TracebackType
from typing import Any, AsyncGenerator, Generator, Type

import attrs
import pytest_asyncio
import sqlalchemy
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient
from opensearchpy.exceptions import RequestError
from sqlalchemy import Engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session
from testcontainers.core.container import DockerContainer  # type: ignore
from testcontainers.postgres import PostgresContainer as _PostgresContainer

from artemis.crud.cities import create_city, create_country, create_geo_subdivision
from artemis.crud.companies import create_company
from artemis.crud.preferences.employment_type import create_employment_type
from artemis.crud.preferences.job_title import create_job_title
from artemis.crud.preferences.work_environment import create_work_environment
from artemis.db.database import Base, get_db
from artemis.db.models import (
    City,
    Company,
    Country,
    EmploymentType,
    GeoSubdivision,
    JobField,
    JobTitle,
    JobTitleSynonym,
    WorkEnvironment,
)
from artemis.extensions.auth import zensearch_auth as auth
from artemis.main import app
from artemis.services.opensearch import MappingProperties
from artemis.services.posting_search import (
    PostingSearchService,
    get_posting_search_service,
)
from artemis.types.internal.crud.companies import CompanyCreate


@attrs.define
class PostgresContainer:
    _container: _PostgresContainer
    name: str

    @classmethod
    def create(cls, database: str) -> "PostgresContainer":
        name = "postgres"
        container = _PostgresContainer(
            image="pgvector/pgvector:pg14", dbname=database, username="postgres"
        )

        return cls(name=name, container=container)

    def get_connection_url(self) -> Any | str:
        return self._container.get_connection_url()

    def get_engine(self) -> Engine:
        return sqlalchemy.create_engine(self.get_connection_url())

    def connect(self) -> sqlalchemy.Connection:
        return self.get_engine().connect()

    def migrate(
        self,
        revision: str = "head",
        **config_items: str,
    ) -> None:
        command.upgrade(
            self.create_alembic_config(
                **config_items,
            ),
            revision,
        )

    def check(self) -> None:
        command.check(self.create_alembic_config())

    def __enter__(self) -> "PostgresContainer":
        self._container.start()
        return self

    def __exit__(
        self,
        exc_type: Type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        self._container.stop()

    def create_alembic_config(self, **config_items: str) -> Config:
        alembic_cfg = Config()

        alembic_cfg.set_main_option("script_location", "artemis/db/alembic")
        alembic_cfg.set_main_option("sqlalchemy.url", self.get_connection_url())

        for key, value in config_items.items():
            alembic_cfg.set_main_option(key, value)

        return alembic_cfg


@pytest_asyncio.fixture(scope="session")
def database() -> Generator[PostgresContainer, None, None]:
    """Spin up database for tests."""
    with PostgresContainer.create(database="zen") as postgres:
        postgres.migrate()
        Base.metadata.drop_all(bind=postgres.get_engine())
        Base.metadata.create_all(bind=postgres.get_engine())

        yield postgres

        Base.metadata.drop_all(bind=postgres.get_engine())


@pytest_asyncio.fixture(scope="function")
async def session(database: PostgresContainer) -> AsyncGenerator[AsyncSession, None]:
    _, url = database.get_connection_url().split("://")
    engine = create_async_engine("postgresql+asyncpg://" + url)
    connection = await engine.connect()

    transaction = await connection.begin()
    session_factory = async_sessionmaker(
        bind=connection,
        expire_on_commit=False,
    )
    session = session_factory()

    nested = await connection.begin_nested()

    @sa.event.listens_for(session.sync_session, "after_transaction_end")
    def end_savepoint(session, transaction):
        nonlocal nested

        if not nested.is_active:
            nested = connection.sync_connection.begin_nested()

    yield session

    await transaction.rollback()
    await session.close()
    await connection.close()


@pytest_asyncio.fixture(scope="session")
async def opensearch() -> AsyncGenerator[DockerContainer, None]:
    with DockerContainer("opensearchproject/opensearch:2.13.0").with_exposed_ports(
        9200, 9600
    ).with_env("discovery.type", "single-node").with_env(
        "DISABLE_SECURITY_PLUGIN", "true"
    ).with_env(
        "DISABLE_INSTALL_DEMO_CONFIG", None if os.getenv("CI") else "true"
    ).with_env(
        "_JAVA_OPTIONS", None if os.getenv("CI") else "-XX:UseSVE=0"
    ) as container:
        es = PostingSearchService(port=container.get_exposed_port(9200))
        attempts = 0

        while True:
            print("Waiting for OpenSearch to start")

            if attempts > 20:
                raise Exception("OpenSearch failed to start")

            async with es.client:
                if await es.client.ping():
                    break

            attempts += 1
            time.sleep(5)

        yield container


@pytest_asyncio.fixture(scope="function", autouse=True)
async def posting_search_service(
    opensearch: DockerContainer,
) -> AsyncGenerator[PostingSearchService, None]:
    es = PostingSearchService(port=opensearch.get_exposed_port(9200))

    try:
        await es.create_index()
        await es.create_mapping(MappingProperties(type="geo_point", name="coordinates"))
    except RequestError as e:
        if e.error == "resource_already_exists_exception":
            async with es.client:
                await es.client.indices.delete(index=es.index_name)
                await es.create_index()
        else:
            raise e

    yield es

    try:
        async with es.client:
            await es.client.indices.delete(index=es.index_name)
    except Exception:
        pass


@dataclass
class MockPropelUser:
    email: str
    user_id: str
    properties: dict


@pytest_asyncio.fixture()
async def client(
    session: AsyncSession, posting_search_service: PostingSearchService
) -> AsyncGenerator[TestClient, None]:
    async def override_get_db() -> AsyncGenerator[Session, None]:
        yield session

    async def override_get_pss() -> AsyncGenerator[PostingSearchService, None]:
        yield posting_search_service

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_posting_search_service] = override_get_pss
    app.dependency_overrides[auth.require_user] = lambda: MockPropelUser(
        "foo", "bar", {}
    )
    app.dependency_overrides[auth.optional_user] = lambda: MockPropelUser(
        "foo", "bar", {}
    )

    yield AsyncClient(transport=ASGITransport(app=app), base_url="http://test")

    del app.dependency_overrides[get_db]
    del app.dependency_overrides[get_posting_search_service]
    del app.dependency_overrides[auth.require_user]


@pytest_asyncio.fixture()
async def fulltime(session: AsyncSession) -> EmploymentType:
    return await create_employment_type(db=session, employment_type_name="Full-time")


@pytest_asyncio.fixture()
async def remote(session: AsyncSession) -> WorkEnvironment:
    return await create_work_environment(db=session, work_environment_name="Remote")


@pytest_asyncio.fixture()
async def hybrid(session: AsyncSession) -> WorkEnvironment:
    return await create_work_environment(db=session, work_environment_name="Hybrid")


@pytest_asyncio.fixture()
async def onsite(session: AsyncSession) -> WorkEnvironment:
    return await create_work_environment(db=session, work_environment_name="On site")


@pytest_asyncio.fixture()
async def usa(session: AsyncSession) -> Country:
    return await create_country(db=session, name="United States", iso2="US", iso3="USA")


@pytest_asyncio.fixture()
async def massachusetts(session: AsyncSession, usa: Country) -> GeoSubdivision:
    return await create_geo_subdivision(
        db=session, name="Massachusetts", country_id=usa.id
    )


@pytest_asyncio.fixture()
async def new_york_state(session: AsyncSession, usa: Country) -> GeoSubdivision:
    return await create_geo_subdivision(db=session, name="New York", country_id=usa.id)


@pytest_asyncio.fixture()
async def boston(
    session: AsyncSession, usa: Country, massachusetts: GeoSubdivision
) -> City:
    return await create_city(
        db=session,
        name="Boston",
        latitude=42.3601,
        longitude=-71.0589,
        country_id=usa.id,
        geo_subdivision_id=massachusetts.id,
        capital="admin",
        population=1_000_000,
        simplemaps_id=999_999,
    )


@pytest_asyncio.fixture()
async def worcester(
    session: AsyncSession, usa: Country, massachusetts: GeoSubdivision
) -> City:
    return await create_city(
        db=session,
        name="Worcester",
        latitude=42.2626,
        longitude=-71.8023,
        country_id=usa.id,
        geo_subdivision_id=massachusetts.id,
        capital="admin",
        population=1_000_000,
        simplemaps_id=31_415_926,
    )


@pytest_asyncio.fixture()
async def deerfield(
    session: AsyncSession, usa: Country, massachusetts: GeoSubdivision
) -> City:
    return await create_city(
        db=session,
        name="Deerfield",
        latitude=42.5446,
        longitude=-72.6056,
        country_id=usa.id,
        geo_subdivision_id=massachusetts.id,
        capital="admin",
        population=1_000_000,
        simplemaps_id=314_159,
    )


@pytest_asyncio.fixture()
async def cambridge(
    session: AsyncSession, usa: Country, massachusetts: GeoSubdivision
) -> City:
    return await create_city(
        db=session,
        name="Cambridge",
        latitude=42.3736,
        longitude=-71.1097,
        country_id=usa.id,
        geo_subdivision_id=massachusetts.id,
        capital="admin",
        population=1_000_000,
        simplemaps_id=123_456,
    )


@pytest_asyncio.fixture()
async def nyc(
    session: AsyncSession, usa: Country, new_york_state: GeoSubdivision
) -> City:
    return await create_city(
        db=session,
        name="New York City",
        latitude=40.7128,
        longitude=-74.0060,
        country_id=usa.id,
        geo_subdivision_id=new_york_state.id,
        capital="admin",
        population=1_000_000,
        simplemaps_id=999_000,
    )


@pytest_asyncio.fixture()
async def albany(
    session: AsyncSession, usa: Country, new_york_state: GeoSubdivision
) -> City:
    return await create_city(
        db=session,
        name="Albany",
        latitude=42.6526,
        longitude=-73.7562,
        country_id=usa.id,
        geo_subdivision_id=new_york_state.id,
        capital="admin",
        population=1_000_000,
        simplemaps_id=141_596,
    )


@pytest_asyncio.fixture()
async def strava(session: AsyncSession) -> Company:
    return await create_company(
        db=session,
        company=CompanyCreate(
            name="Strava",
            ats_api_url="https://boards-api.greenhouse.io/v1/boards/strava/jobs",
            site_url="https://strava.com",
            ats_name="Greenhouse",
            favicon_s3_key="foo/bar/baz.png",
            board_url="https://boards.greenhouse.io/foo",
            description="This is Strava!",
            staging_area_id=1,
        ),
    )


@pytest_asyncio.fixture()
async def alltrails(session: AsyncSession) -> Company:
    return await create_company(
        db=session,
        company=CompanyCreate(
            name="AllTrails",
            ats_api_url="https://boards-api.greenhouse.io/v1/boards/alltrails/jobs",
            site_url="https://alltrails.com",
            ats_name="Greenhouse",
            description="Opt Outside",
            favicon_s3_key="foo/bar/alltrails.png",
            board_url="https://boards.greenhouse.io/alltrails",
            staging_area_id=2,
        ),
    )


@pytest_asyncio.fixture()
async def engineering(session: AsyncSession) -> JobField:
    db_field = JobField(name="Engineering")
    session.add(db_field)
    await session.commit()
    await session.refresh(db_field)

    return db_field


@pytest_asyncio.fixture()
async def design_ux(session: AsyncSession) -> JobField:
    db_field = JobField(name="Design / UX")
    session.add(db_field)
    await session.commit()
    await session.refresh(db_field)

    return db_field


@pytest_asyncio.fixture()
async def software_engineer(session: AsyncSession, engineering: JobField) -> JobTitle:
    db_title = await create_job_title(
        db=session, name="Software Engineer", job_field_id=engineering.id
    )

    return (
        await session.execute(
            sa.select(
                JobTitleSynonym.id.label("job_title_synonym_id"),
                JobTitle.id.label("job_title_id"),
                JobTitleSynonym.name.label("job_title_synonym_name"),
                JobTitle.name.label("job_title_name"),
                JobTitle.job_field_id.label("job_field_id"),
            )
            .join(JobTitle, JobTitleSynonym.job_title_id == JobTitle.id)
            .filter(JobTitleSynonym.job_title_id == db_title.id)
        )
    ).first()


@pytest_asyncio.fixture()
async def frontend_engineer(session: AsyncSession, engineering: JobField) -> JobTitle:
    db_title = await create_job_title(
        db=session, name="Frontend Engineer", job_field_id=engineering.id
    )

    return (
        await session.execute(
            sa.select(
                JobTitleSynonym.id.label("job_title_synonym_id"),
                JobTitle.id.label("job_title_id"),
                JobTitleSynonym.name.label("job_title_synonym_name"),
                JobTitle.name.label("job_title_name"),
                JobTitle.job_field_id.label("job_field_id"),
            )
            .join(JobTitle, JobTitleSynonym.job_title_id == JobTitle.id)
            .filter(JobTitleSynonym.job_title_id == db_title.id)
        )
    ).first()


@pytest_asyncio.fixture()
async def graphic_designer(session: AsyncSession, design_ux: JobField) -> JobTitle:
    db_title = await create_job_title(
        db=session, name="Graphic Designer", job_field_id=design_ux.id
    )

    return (
        await session.execute(
            sa.select(
                JobTitleSynonym.id.label("job_title_synonym_id"),
                JobTitle.id.label("job_title_id"),
                JobTitleSynonym.name.label("job_title_synonym_name"),
                JobTitle.name.label("job_title_name"),
                JobTitle.job_field_id.label("job_field_id"),
            )
            .join(JobTitle, JobTitleSynonym.job_title_id == JobTitle.id)
            .filter(JobTitleSynonym.job_title_id == db_title.id)
        )
    ).first()


@pytest_asyncio.fixture()
async def ux_designer(session: AsyncSession, design_ux: JobField) -> JobTitle:
    db_title = await create_job_title(
        db=session, name="UX Designer", job_field_id=design_ux.id
    )

    return (
        await session.execute(
            sa.select(
                JobTitleSynonym.id.label("job_title_synonym_id"),
                JobTitle.id.label("job_title_id"),
                JobTitleSynonym.name.label("job_title_synonym_name"),
                JobTitle.name.label("job_title_name"),
                JobTitle.job_field_id.label("job_field_id"),
            )
            .join(JobTitle, JobTitleSynonym.job_title_id == JobTitle.id)
            .filter(JobTitleSynonym.job_title_id == db_title.id)
        )
    ).first()
