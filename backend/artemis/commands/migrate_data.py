import argparse
import asyncio
import os

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine

from artemis.common.asyncio import gather_max_concurrency
from artemis.db import database
from artemis.services.company_ingestion import ingest_company
from artemis.telemetry.logging.logger import logger
from artemis.types.internal.crud.companies import RawCompanyToIngest


async def backfill_countries(db: AsyncConnection) -> None:
    countries = (
        await db.execute(text("SELECT name, iso2, iso3 FROM countries"))
    ).fetchall()

    query = """
        WITH inputs AS (
            SELECT UNNEST(CAST(:names AS TEXT[])) AS name, UNNEST(CAST(:iso2s AS TEXT[])) AS iso2, UNNEST(CAST(:iso3s AS TEXT[])) AS iso3
        )

        INSERT INTO country (name, iso2, iso3)
        SELECT i.name, i.iso2, i.iso3
        FROM inputs i
        ON CONFLICT DO NOTHING
    """

    async with database.SessionManager() as local_db:
        names = [row[0] for row in countries]
        iso2s = [row[1] for row in countries]
        iso3s = [row[2] for row in countries]

        await local_db.execute(
            text(query), {"names": names, "iso2s": iso2s, "iso3s": iso3s}
        )
        await local_db.commit()


async def backfill_geo_subdivisions(db: AsyncConnection) -> None:
    subdivisions = (
        await db.execute(
            text(
                "SELECT s.name, c.iso2 FROM geo_subdivisions s JOIN countries c ON s.country_id = c.id"
            )
        )
    ).fetchall()

    async with database.SessionManager() as local_db:
        query = text(
            """
            WITH inputs AS (
                SELECT UNNEST(CAST(:names AS TEXT[])) AS name, UNNEST(CAST(:country_iso2s AS TEXT[])) AS country_iso2
            )

            INSERT INTO geo_subdivision (name, country_id)
            SELECT i.name, c.id
            FROM inputs i
            JOIN country c ON i.country_iso2 = c.iso2
            ON CONFLICT DO NOTHING
            """
        )

        names = [row[0] for row in subdivisions]
        country_iso2s = [row[1] for row in subdivisions]

        await local_db.execute(query, {"names": names, "country_iso2s": country_iso2s})
        await local_db.commit()


async def backfill_cities(db: AsyncConnection) -> None:
    cities = (
        await db.execute(
            text(
                """
                SELECT ci.name, ci.latitude, ci.longitude, c.iso2, s.name
                FROM cities ci
                LEFT JOIN geo_subdivisions s ON ci.geo_subdivision_id = s.id
                JOIN countries c ON ci.country_id = c.id
                WHERE ci.name IS NOT NULL AND c.iso2 IS NOT NULL
                """
            )
        )
    ).fetchall()

    async with database.SessionManager() as local_db:
        query = text(
            """
            WITH inputs AS (
                SELECT
                    UNNEST(CAST(:names AS TEXT[])) AS name,
                    UNNEST(CAST(:latitude AS FLOAT[])) AS latitude,
                    UNNEST(CAST(:longitude AS FLOAT[])) AS longitude,
                    UNNEST(CAST(:country_iso2s AS TEXT[])) AS country_iso2,
                    UNNEST(CAST(:subdivision_names AS TEXT[])) AS subdivision_name
            )

            INSERT INTO city (name, latitude, longitude, country_id, geo_subdivision_id)
            SELECT i.name, i.latitude, i.longitude, c.id, s.id
            FROM inputs i
            LEFT JOIN country c ON i.country_iso2 = c.iso2
            LEFT JOIN geo_subdivision s ON i.subdivision_name = s.name AND s.country_id = c.id
            WHERE
                i.name IS NOT NULL
                AND c.id IS NOT NULL
            ON CONFLICT DO NOTHING
            """
        )

        names = [row[0] for row in cities]
        latitudes = [row[1] for row in cities]
        longitudes = [row[2] for row in cities]
        country_iso2s = [row[3] for row in cities]
        subdivision_names = [row[4] for row in cities]

        await local_db.execute(
            query,
            {
                "names": names,
                "latitude": latitudes,
                "longitude": longitudes,
                "country_iso2s": country_iso2s,
                "subdivision_names": subdivision_names,
            },
        )
        await local_db.commit()


async def backfill_employment_types(db: AsyncConnection) -> None:
    employment_types = (
        await db.execute(text("SELECT name FROM employment_types"))
    ).fetchall()

    query = """
        WITH inputs AS (
            SELECT UNNEST(CAST(:names AS TEXT[])) AS name
        )

        INSERT INTO employment_type (name)
        SELECT i.name
        FROM inputs i
        ON CONFLICT DO NOTHING
    """

    async with database.SessionManager() as local_db:
        names = [row[0] for row in employment_types]

        await local_db.execute(text(query), {"names": names})
        await local_db.commit()


async def backfill_work_environments(db: AsyncConnection) -> None:
    work_environments = (
        await db.execute(text("SELECT name FROM work_environments"))
    ).fetchall()

    query = """
        WITH inputs AS (
            SELECT UNNEST(CAST(:names AS TEXT[])) AS name
        )

        INSERT INTO work_environment (name)
        SELECT i.name
        FROM inputs i
        ON CONFLICT DO NOTHING
    """

    async with database.SessionManager() as local_db:
        names = [row[0] for row in work_environments]

        await local_db.execute(text(query), {"names": names})
        await local_db.commit()


async def backfill_job_fields(db: AsyncConnection) -> None:
    job_fields = (
        await db.execute(text("SELECT name FROM job_fields WHERE name = 'Engineering'"))
    ).fetchall()

    query = """
        WITH inputs AS (
            SELECT UNNEST(CAST(:names AS TEXT[])) AS name
        )

        INSERT INTO job_field (name)
        SELECT i.name
        FROM inputs i
        ON CONFLICT DO NOTHING
    """

    async with database.SessionManager() as local_db:
        names = [row[0] for row in job_fields]

        await local_db.execute(text(query), {"names": names})
        await local_db.commit()


async def backfill_job_titles(db: AsyncConnection) -> None:
    job_titles = (
        await db.execute(
            text(
                "SELECT t.name, f.name AS field_name FROM job_titles t JOIN job_fields f ON t.job_field_id = f.id"
            )
        )
    ).fetchall()

    query = """
        WITH inputs AS (
            SELECT
                UNNEST(CAST(:names AS TEXT[])) AS name,
                UNNEST(CAST(:field_names AS TEXT[])) AS field_name
        )

        INSERT INTO job_title (name, job_field_id)
        SELECT i.name, f.id
        FROM inputs i
        JOIN job_field f ON i.field_name = f.name
        ON CONFLICT DO NOTHING
    """

    async with database.SessionManager() as local_db:
        names = [row[0] for row in job_titles]
        field_names = [row[1] for row in job_titles]

        await local_db.execute(
            text(query), {"names": names, "field_names": field_names}
        )
        await local_db.commit()


async def backfill_job_title_synonyms(db: AsyncConnection) -> None:
    job_title_synonyms = (
        await db.execute(
            text(
                "SELECT s.name, t.name AS title_name FROM job_title_synonyms s JOIN job_titles t ON s.job_title_id = t.id"
            )
        )
    ).fetchall()

    query = """
        WITH inputs AS (
            SELECT
                UNNEST(CAST(:names AS TEXT[])) AS name,
                UNNEST(CAST(:title_names AS TEXT[])) AS title_name
        )

        INSERT INTO job_title_synonym (name, job_title_id)
        SELECT i.name, t.id
        FROM inputs i
        JOIN job_title t ON i.title_name = t.name
        ON CONFLICT DO NOTHING
    """

    async with database.SessionManager() as local_db:
        names = [row[0] for row in job_title_synonyms]
        title_names = [row[1] for row in job_title_synonyms]

        await local_db.execute(
            text(query), {"names": names, "title_names": title_names}
        )
        await local_db.commit()


async def backfill_companies(
    db: AsyncConnection,
    limit: int | None = None,
    offset: int = 0,
    max_concurrency: int = 10,
) -> None:
    logger.info(
        f"Starting company backfill with limit={limit}, offset={offset}, max_concurrency={max_concurrency}"
    )

    query = """
        SELECT name, UPPER(ats_name) AS ats, site_url, ats_api_url, board_url, description
        FROM companies
        WHERE
            ats_name IN ('Greenhouse', 'Lever', 'Ashby')
            AND NOT ats_is_incorrect
            AND id IN (
                SELECT DISTINCT company_id
                FROM postings
                WHERE
                    is_open
                    AND last_opened_at >= (NOW() - INTERVAL '90 days')
                    AND country_id = (
                        SELECT id
                        FROM countries
                        WHERE iso2 = 'US'
                    )
                    AND (
                        city_id IN (
                            SELECT c.id
                            FROM cities c
                            JOIN geo_subdivisions s ON c.geo_subdivision_id = s.id
                            WHERE s.name = 'Massachusetts'
                        )
                        OR work_environment_id = 3 -- Remote
                    )
                    AND job_title_synonym_id IN (
                        SELECT s.id
                        FROM job_title_synonyms s
                        JOIN job_titles t ON s.job_title_id = t.id
                        JOIN job_fields f ON t.job_field_id = f.id
                        WHERE f.name = 'Engineering'
                    )
            )
            AND company_industry_id NOT IN (
                7,  -- Cannabis
                11, -- Crypto / Blockchain
                18, -- Emerging Tech
                22, -- Gaming
                23, -- Government / Defense
                26, -- Insurance
                33, -- Sports / Gambling
                40, -- Consulting
                50, -- Religion
                51, -- Recruiters / Staffing
                52, -- VC
                59, -- Social Networking
                60, -- Jobs Marketplaces
                65  -- Quantum
            )
        ORDER BY id
        OFFSET :offset
    """

    if limit is not None:
        query += " LIMIT :limit"

    params = {"offset": offset}
    if limit is not None:
        params["limit"] = limit

    logger.info("Executing query to fetch companies from production database")
    companies = (await db.execute(text(query), params)).fetchall()
    logger.info(f"Fetched {len(companies)} companies from production database")

    to_ingest = [
        RawCompanyToIngest(
            name=row[0],
            ats=row[1],
            site_url=row[2],
            ats_api_url=row[3],
            board_url=row[4],
            description=row[5],
        )
        for row in companies
    ]

    logger.info(f"Prepared {len(to_ingest)} companies for ingestion")

    async def ingest(idx: int, company: RawCompanyToIngest) -> None:
        try:
            logger.info(
                f"[{idx + 1}/{len(to_ingest)}] Starting ingestion for company: {company.name}"
            )
            async with database.SessionManager() as local_db:
                await ingest_company(local_db, company)
            logger.info(
                f"[{idx + 1}/{len(to_ingest)}] Successfully ingested company: {company.name}"
            )
        except Exception as e:
            logger.error(
                f"[{idx + 1}/{len(to_ingest)}] Failed to ingest company: {company.name}",
                exc_info=e,
            )
            raise

    logger.info(f"Starting concurrent ingestion with max_concurrency={max_concurrency}")
    await gather_max_concurrency(
        *[ingest(i, c) for i, c in enumerate(to_ingest)],
        max_concurrency=max_concurrency,
    )
    logger.info("Completed all company ingestions")


async def main(
    limit: int | None = None, offset: int = 0, max_concurrency: int = 10
) -> None:
    logger.info("Starting data migration")

    prod_db = os.getenv("ZEN_PRODUCTION_DB_URL", "").replace(
        "postgresql://", "postgresql+asyncpg://"
    )
    logger.info("Connecting to production database")
    engine = create_async_engine(prod_db, echo=False)
    async with engine.begin() as conn:
        logger.info("Starting backfill_countries")
        await backfill_countries(conn)
        logger.info("Completed backfill_countries")

        logger.info("Starting backfill_geo_subdivisions")
        await backfill_geo_subdivisions(conn)
        logger.info("Completed backfill_geo_subdivisions")

        logger.info("Starting backfill_cities")
        await backfill_cities(conn)
        logger.info("Completed backfill_cities")

        logger.info("Starting backfill_employment_types")
        await backfill_employment_types(conn)
        logger.info("Completed backfill_employment_types")

        logger.info("Starting backfill_work_environments")
        await backfill_work_environments(conn)
        logger.info("Completed backfill_work_environments")

        logger.info("Starting backfill_job_fields")
        await backfill_job_fields(conn)
        logger.info("Completed backfill_job_fields")

        logger.info("Starting backfill_job_titles")
        await backfill_job_titles(conn)
        logger.info("Completed backfill_job_titles")

        logger.info("Starting backfill_job_title_synonyms")
        await backfill_job_title_synonyms(conn)
        logger.info("Completed backfill_job_title_synonyms")

        logger.info("Starting backfill_companies")
        await backfill_companies(
            conn, limit=limit, offset=offset, max_concurrency=max_concurrency
        )
        logger.info("Completed backfill_companies")

    logger.info("Data migration completed successfully")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Migrate data from production database"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Number of companies to ingest (default: all)",
    )
    parser.add_argument(
        "--offset",
        type=int,
        default=0,
        help="Offset for company ingestion (default: 0)",
    )
    parser.add_argument(
        "--max-concurrency",
        type=int,
        default=10,
        help="Maximum number of concurrent company ingestions (default: 10)",
    )
    args = parser.parse_args()

    asyncio.run(
        main(limit=args.limit, offset=args.offset, max_concurrency=args.max_concurrency)
    )
