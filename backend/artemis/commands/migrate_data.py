import os
import asyncpg
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, AsyncConnection
from sqlalchemy import text
import asyncio
from artemis.db import models, database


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


async def main() -> None:
    prod_db = os.getenv("ZEN_PRODUCTION_DB_URL").replace(
        "postgresql://", "postgresql+asyncpg://"
    )
    engine = create_async_engine(prod_db, echo=False)
    async with engine.begin() as conn:
        await backfill_countries(conn)
        await backfill_geo_subdivisions(conn)
        await backfill_cities(conn)


if __name__ == "__main__":
    asyncio.run(main())
