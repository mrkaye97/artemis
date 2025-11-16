import json
from datetime import UTC, datetime, timedelta, timezone
from typing import Sequence, cast
from uuid import UUID

import asyncpg
from bs4 import BeautifulSoup
from Levenshtein import distance
from pgqueuer import PgQueuer
from pgqueuer.db import AsyncpgDriver
from pgqueuer.models import Job, Schedule
from pgqueuer.queries import Queries
from sqlalchemy import String, and_, exists, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.common.asyncio import gather_max_concurrency
from artemis.common.core import chunk, remove_non_alphas
from artemis.config import settings
from artemis.crud.companies import (
    list_companies_for_backend_use_only,
    set_last_extraction_result_hash,
)
from artemis.crud.postings import (
    create_posting,
    get_postings_single_company,
    update_posting,
)
from artemis.db.database import SessionManager, engine
from artemis.db.models import Company, Posting
from artemis.etl.posting_collection import (
    extract_postings_from_ats,
    prepare_postings_for_ingestion,
)
from artemis.telemetry.logging.logger import logger
from artemis.telemetry.tracing import get_tracer
from artemis.types.internal.crud.postings import PostingUpdate
from artemis.types.internal.posting_parsing import JobPosting


async def find_missing_postings_by_url(
    db: AsyncSession,
    urls: list[str],
) -> set[str]:
    urls_subq = (
        text("SELECT unnest(cast(:urls as text[])) as link_href")
        .columns(link_href=String)
        .params(urls=tuple(urls))
    ).subquery("urls_subq")

    query = select(urls_subq.c.link_href).where(
        ~exists().where(Posting.link_href == urls_subq.c.link_href)
    )

    return set(cast(Sequence[str], (await db.scalars(query)).all()))


async def ingest_new_postings(
    db: AsyncSession, postings: list[JobPosting], company_id: UUID
) -> None:
    missing_hrefs = await find_missing_postings_by_url(
        db,
        urls=[posting.href for posting in postings],
    )

    new_postings_to_ingest = await prepare_postings_for_ingestion(
        db,
        parsed_postings=[
            posting for posting in postings if posting.href in missing_hrefs
        ],
        company_id=company_id,
    )

    logger.info(
        f"Ingesting {len(new_postings_to_ingest)} new postings for company {company_id}"
    )

    for posting in new_postings_to_ingest:
        values = posting.model_dump()
        values.pop("content__html")

        await create_posting(
            db,
            posting=posting,
        )


async def update_open_closed_statuses(
    db: AsyncSession,
    company_id: UUID,
    parsed_postings: list[JobPosting],
) -> list[UUID]:
    postings = [p.href for p in parsed_postings]

    ## If the posting is _not_ present in the list of postings, we need to close it
    should_close = and_(Posting.link_href.notin_(postings), Posting.is_open)

    close_stmt = (
        update(Posting)
        .returning(Posting.id)
        .where(
            Posting.company_id == company_id,
            should_close,
        )
        .values(
            is_open=False,
            last_closed_at=datetime.now(tz=timezone.utc),
        )
    )

    await db.commit()
    closed_postings = list((await db.execute(close_stmt)).all())

    ## If the posting is present in the list of postings and is not open, we need to open it
    should_open = and_(Posting.link_href.in_(postings), ~Posting.is_open)
    reopen_stmt = (
        update(Posting)
        .returning(Posting.id)
        .where(
            Posting.company_id == company_id,
            should_open,
        )
        .values(is_open=True, last_opened_at=datetime.now(tz=timezone.utc))
    )

    reopened_postings = list((await db.execute(reopen_stmt)).all())
    await db.commit()

    return [p.t[0] for p in closed_postings + reopened_postings]


async def sync_posting_open_closed_statuses(
    db: AsyncSession,
    company_id: UUID,
    parsed_postings: list[JobPosting],
) -> None:
    await update_open_closed_statuses(
        db,
        company_id=company_id,
        parsed_postings=parsed_postings,
    )


async def update_existing_postings(
    db: AsyncSession,
    company_id: UUID,
    parsed_postings: list[JobPosting],
) -> None:
    existing_postings = await get_postings_single_company(
        db, company_id=company_id, only_open=True
    )

    ## Finally, we loop over each posting that already exists in the db
    ## and update it with the new data we just collected if the posting has been updated
    for posting_to_update in parsed_postings:
        existing_posting = next(
            filter(
                lambda x: x.link_href == posting_to_update.href,
                existing_postings,
            ),
            None,
        )

        if not existing_posting:
            continue

        if (
            posting_to_update.text != existing_posting.link_text
            or posting_to_update.content__html != existing_posting.content__html
        ):
            await update_posting(
                db,
                id=existing_posting.id,
                updates=PostingUpdate(
                    link_text=posting_to_update.text,
                    content__html=posting_to_update.content__html,
                    content__text=remove_non_alphas(
                        BeautifulSoup(
                            posting_to_update.content__html, "html.parser"
                        ).get_text(" ")
                    )
                    if posting_to_update.content__html
                    else None,
                ),
            )

        if distance(
            posting_to_update.content__html or "",
            existing_posting.content__html or "",
        ) > 250 or (
            settings.env != "PROD"
            and posting_to_update.text != existing_posting.link_text
        ):
            to_update = (
                await prepare_postings_for_ingestion(
                    db,
                    parsed_postings=[posting_to_update],
                    company_id=company_id,
                )
            )[0]

            ## For logging purposes, we want to remove the content__html field
            new_values = to_update.model_dump()
            new_values.pop("content__html")

            await update_posting(
                db,
                id=existing_posting.id,
                updates=PostingUpdate(
                    link_text=to_update.link_text,
                    content__html=to_update.content__html,
                    content__text=remove_non_alphas(
                        BeautifulSoup(to_update.content__html, "html.parser").get_text(
                            " "
                        )
                    )
                    if to_update.content__html
                    else None,
                    city__freetext=to_update.city__freetext,
                    country__freetext=to_update.country__freetext,
                    city_id=to_update.city_id,
                    country_id=to_update.country_id,
                    geo_subdivision_id=to_update.geo_subdivision_id,
                    employment_type_id=to_update.employment_type_id,
                    job_title_synonym_id=to_update.job_title_synonym_id,
                    work_environment_id=to_update.work_environment_id,
                    years_of_experience=to_update.years_of_experience,
                    salary__maximum=to_update.salary__maximum,
                    salary__minimum=to_update.salary__minimum,
                ),
            )


async def ingest_postings(
    company_id: UUID, parsed_postings: list[JobPosting], result_hash: str
) -> None:
    if not parsed_postings:
        return None

    async with SessionManager() as db:
        await ingest_new_postings(
            db,
            postings=parsed_postings,
            company_id=company_id,
        )

        await sync_posting_open_closed_statuses(
            db,
            company_id=company_id,
            parsed_postings=parsed_postings,
        )

        await update_existing_postings(
            db,
            company_id=company_id,
            parsed_postings=parsed_postings,
        )

        await set_last_extraction_result_hash(
            db, company_id=company_id, hash=result_hash
        )


async def fetch_company_ids_with_working_atses(db: AsyncSession) -> Sequence[UUID]:
    return (
        await db.scalars(
            select(Company.id).filter(
                Company.ats_is_incorrect.is_(False),
            )
        )
    ).all()


async def get_companies_by_id_offset(
    db: AsyncSession, company_id_offset: int
) -> Sequence[Company]:
    return (
        await db.scalars(
            select(Company)
            .filter(Company.id > company_id_offset)
            .order_by(Company.id)
            .limit(250)
        )
    ).all()


async def create_pgqueuer() -> tuple[PgQueuer, Queries]:
    conn = await asyncpg.connect(settings.database_url)
    driver = AsyncpgDriver(conn)
    pgq = PgQueuer(driver)
    q = Queries(driver)

    return pgq, q


async def main() -> PgQueuer:
    logger.info("Starting worker...")
    pgq, q = await create_pgqueuer()
    tracer = get_tracer("artemis.worker")

    @pgq.entrypoint("ingest_postings")
    async def perform_ingestion(job: Job) -> None:
        logger.info("Ingesting postings...")
        with tracer.start_as_current_span("artemis.worker.perform_posting_ingestion"):
            if not job.payload:
                return None

            company_ids = cast(list[UUID], json.loads(job.payload.decode("utf-8")))

            async with SessionManager() as db:
                companies = await list_companies_for_backend_use_only(
                    db, company_ids=company_ids
                )

            extraction_results = await gather_max_concurrency(
                *[extract_postings_from_ats(company=company) for company in companies],
                max_concurrency=5,
            )

            for record in extraction_results:
                if not record:
                    continue

                await ingest_postings(
                    company_id=record.company_id,
                    parsed_postings=record.postings,
                    result_hash=record.result_hash,
                )

    @pgq.schedule("analyze_tables", "0 * * * *")
    async def analyze_tables(schedule: Schedule) -> None:
        with tracer.start_as_current_span("artemis.worker.analyze_tables"):
            logger.info("running analyze")

            async with engine.connect() as conn:
                conn = await conn.execution_options(isolation_level="AUTOCOMMIT")
                await conn.execute(text("VACUUM ANALYZE"))

    @pgq.schedule("create_posting_partitions", "0 12 * * *")
    async def create_partitions(schedule: Schedule) -> None:
        with tracer.start_as_current_span("artemis.worker.create_posting_partitions"):
            last_monday = (
                (datetime.now(UTC) - timedelta(days=datetime.now(UTC).weekday()))
                .date()
                .isoformat()
            )
            next_monday = (
                (
                    datetime.now(UTC)
                    - timedelta(days=datetime.now(UTC).weekday())
                    + timedelta(days=7)
                )
                .date()
                .isoformat()
            )

            logger.info(
                f"creating posting partition from {last_monday} to {next_monday}"
            )

            async with SessionManager() as db:
                await db.execute(
                    text(
                        f"""
                        CREATE TABLE IF NOT EXISTS posting_true_{last_monday.replace('-', '_')}
                            PARTITION OF posting_true
                            FOR VALUES FROM ('{last_monday}') TO ('{next_monday}')
                        """
                    )
                )
                await db.execute(
                    text(
                        f"""
                        CREATE TABLE IF NOT EXISTS posting_false_{last_monday.replace('-', '_')}
                            PARTITION OF posting_false
                            FOR VALUES FROM ('{last_monday}') TO ('{next_monday}')
                        """
                    )
                )

                await db.commit()

    @pgq.schedule("dispatch_posting_ingestion_cron", "0 0 * * *")
    async def dispatch_posting_ingestion_cron(schedule: Schedule) -> None:
        with tracer.start_as_current_span(
            "artemis.worker.dispatch_posting_ingestion_cron"
        ) as span:
            async with SessionManager() as db:
                company_ids = await fetch_company_ids_with_working_atses(db)
                span.set_attribute("company_ids_count", len(company_ids))

                for c in chunk(company_ids, 35):
                    encoded_ids = json.dumps(c, default=str).encode("utf-8")
                    await q.enqueue(
                        "ingest_postings",
                        encoded_ids,
                    )

    @pgq.entrypoint("dispatch_posting_ingestion")
    async def dispatch_posting_ingestion(job: Job) -> None:
        with tracer.start_as_current_span(
            "artemis.worker.dispatch_posting_ingestion"
        ) as span:
            async with SessionManager() as db:
                company_ids = await fetch_company_ids_with_working_atses(db)
                span.set_attribute("company_ids_count", len(company_ids))
                serialized_ids = ", ".join([str(cid) for cid in company_ids])
                logger.info(f"fetched company ids {serialized_ids}")

                for c in chunk(company_ids, 35):
                    encoded_ids = json.dumps(c, default=str).encode("utf-8")
                    await q.enqueue(
                        "ingest_postings",
                        encoded_ids,
                    )

    return pgq
