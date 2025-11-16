import asyncio
import os

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine

from artemis.db import database
from artemis.telemetry.logging.logger import logger


async def backfill_population(db: AsyncConnection) -> None:
    cities = (
        await db.execute(
            text(
                """
            SELECT c.name AS city_name, co.iso2 AS country_iso2, g.name AS subdivision_name, c.population
            FROM cities c
            JOIN geo_subdivisions g ON c.geo_subdivision_id = g.id
            JOIN countries co ON c.country_id = co.id
            WHERE c.population IS NOT NULL
        """
            )
        )
    ).fetchall()

    query = """
        WITH inputs AS (
            SELECT UNNEST(CAST(:city_names AS TEXT[])) AS city_name,
            UNNEST(CAST(:country_iso2s AS TEXT[])) AS country_iso2,
            UNNEST(CAST(:subdivision_names AS TEXT[])) AS subdivision_name,
            UNNEST(CAST(:populations AS INTEGER[])) AS population
        ), matched_cities AS (
            SELECT c.id, i.population
            FROM city c
            JOIN geo_subdivision g ON c.geo_subdivision_id = g.id
            JOIN country co ON c.country_id = co.id
            JOIN inputs i ON
                c.name = i.city_name
                AND co.iso2 = i.country_iso2
                AND g.name = i.subdivision_name
            WHERE
                i.subdivision_name IS NOT NULL
                AND i.population IS NOT NULL
        )

        UPDATE city
        SET population = i.population
        FROM matched_cities i
        WHERE city.id = i.id
    """

    async with database.SessionManager() as local_db:
        city_names = [row[0] for row in cities]
        country_iso2s = [row[1] for row in cities]
        subdivision_names = [row[2] for row in cities]
        populations = [row[3] for row in cities]

        await local_db.execute(
            text(query),
            {
                "city_names": city_names,
                "country_iso2s": country_iso2s,
                "subdivision_names": subdivision_names,
                "populations": populations,
            },
        )
        await local_db.commit()


async def main() -> None:
    logger.info("Starting data migration")

    prod_db = os.getenv("ZEN_PRODUCTION_DB_URL", "").replace(
        "postgresql://", "postgresql+asyncpg://"
    )
    logger.info("Connecting to production database")
    engine = create_async_engine(prod_db, echo=False)
    async with engine.begin() as conn:
        logger.info("Starting backfill_countries")
        await backfill_population(conn)
        logger.info("Completed backfill_countries")

    logger.info("Data migration completed successfully")


if __name__ == "__main__":
    asyncio.run(main())
