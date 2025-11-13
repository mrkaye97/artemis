from typing import Annotated, Protocol, Sequence
from uuid import UUID

from pydantic import Field
from sqlalchemy import Row, Select, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.db import models
from artemis.types.internal.crud.preferences import City, Country, GeoSubdivision


class CityQueryResult(Protocol):
    id: UUID
    name: str
    latitude: float | None
    longitude: float | None
    capital: str | None
    population: int | None
    simplemaps_id: UUID | None
    geo_subdivision_id: UUID | None
    country_id: UUID | None
    geo_subdivision_name: str | None
    country_name: str | None
    iso2: str | None
    iso3: str | None
    city__ascii: str | None


def _validate_city(city: CityQueryResult) -> City:
    return City(
        id=city.id,
        geo_subdivision_name=city.geo_subdivision_name,
        country_name=city.country_name,
        name=city.name,
        geo_subdivision_id=city.geo_subdivision_id,
        city__ascii=city.city__ascii,
        latitude=city.latitude,
        longitude=city.longitude,
        capital=city.capital,
        population=city.population,
        simplemaps_id=city.simplemaps_id,
        country_iso2=city.iso2,
        country_id=city.country_id,
    )


def validate_city(city: CityQueryResult | None) -> City | None:
    if not city:
        return None

    return _validate_city(city)


def validate_cities(cities: Sequence[Row[tuple[CityQueryResult]]]) -> list[City]:
    return [_validate_city(city) for city in cities]


def create_base_city_query() -> Select[tuple[CityQueryResult]]:
    return (
        select(models.City)
        .join(
            models.GeoSubdivision,
            models.City.geo_subdivision_id == models.GeoSubdivision.id,
            isouter=True,
        )
        .join(models.Country, models.City.country_id == models.Country.id, isouter=True)
        .with_only_columns(
            models.City.id.label("id"),
            models.City.name.label("city__ascii"),
            models.City.name.label("name"),
            models.Country.name.label("country_name"),
            models.Country.iso2.label("iso2"),
            models.Country.iso3.label("iso3"),
            models.GeoSubdivision.name.label("geo_subdivision_name"),
            models.City.geo_subdivision_id.label("geo_subdivision_id"),
            models.City.latitude.label("latitude"),
            models.City.longitude.label("longitude"),
            models.Country.id.label("country_id"),
        )
    )


async def get_city(db: AsyncSession, city_id: UUID) -> City | None:
    query_result = (
        await db.execute(create_base_city_query().filter(models.City.id == city_id))
    ).first()

    return validate_city(query_result)


async def list_cities(
    db: AsyncSession, skip: int = 0, limit: int | None = None
) -> list[City]:
    query = create_base_city_query().offset(skip).limit(limit)

    return validate_cities((await db.execute(query)).all())


async def create_city(
    db: AsyncSession,
    name: str,
    latitude: float | None = None,
    longitude: float | None = None,
    country_id: UUID | None = None,
    geo_subdivision_id: UUID | None = None,
    capital: str | None = None,
    population: int | None = None,
    simplemaps_id: UUID | None = None,
) -> models.City:
    db_city = models.City(
        name=name,
        latitude=latitude,
        longitude=longitude,
        capital=capital,
        population=population,
        simplemaps_id=simplemaps_id,
        geo_subdivision_id=geo_subdivision_id,
        country_id=country_id,
    )

    db.add(db_city)
    await db.commit()

    return db_city


async def create_country(
    db: AsyncSession,
    name: str,
    iso2: Annotated[str, Field(max_length=2)],
    iso3: Annotated[str, Field(max_length=3)],
) -> models.Country:
    db_country = models.Country(
        name=name,
        iso2=iso2,
        iso3=iso3,
    )

    db.add(db_country)
    await db.commit()

    return db_country


async def create_geo_subdivision(
    db: AsyncSession, name: str, country_id: UUID
) -> models.GeoSubdivision:
    db_state = models.GeoSubdivision(name=name, country_id=country_id)

    db.add(db_state)
    await db.commit()

    return db_state


async def read_all_countries(db: AsyncSession) -> list[Country]:
    db_countries = await db.scalars(select(models.Country))

    return [
        Country(
            id=country.id,
            name=country.name,
            iso2=country.iso2,
            iso3=country.iso3,
        )
        for country in db_countries
    ]


async def read_all_geo_subdivisions(
    db: AsyncSession,
) -> list[GeoSubdivision]:
    db_geos = (await db.scalars(select(models.GeoSubdivision))).all()

    return [
        GeoSubdivision(
            id=geo.id,
            name=geo.name,
            country_id=geo.country_id,
        )
        for geo in db_geos
    ]


async def read_country_by_name(db: AsyncSession, name: str) -> Country | None:
    result = await db.scalar(select(models.Country).filter(models.Country.name == name))

    if not result:
        return None

    return Country(
        id=result.id,
        name=result.name,
        iso2=result.iso2,
        iso3=result.iso3,
    )


async def read_country_by_id(db: AsyncSession, country_id: UUID) -> Country:
    result = (
        await db.execute(select(models.Country).filter(models.Country.id == country_id))
    ).scalar_one()

    return Country(
        id=result.id,
        name=result.name,
        iso2=result.iso2,
        iso3=result.iso3,
    )


async def read_geo_subdivision_by_id(
    db: AsyncSession, geo_subdivision_id: UUID
) -> GeoSubdivision:
    result = (
        await db.execute(
            select(models.GeoSubdivision).filter(
                models.GeoSubdivision.id == geo_subdivision_id
            )
        )
    ).scalar_one()

    return GeoSubdivision(
        id=result.id,
        name=result.name,
        country_id=result.country_id,
    )


async def read_geo_subdivision_by_country_and_name(
    db: AsyncSession, name: str, country: str
) -> GeoSubdivision | None:
    ## NOTE: This could arbitrarily grab the first record
    ## if multiple are returned
    result = await db.scalar(
        select(models.GeoSubdivision)
        .join(models.Country)
        .filter(models.GeoSubdivision.name == name, models.Country.name == country)
    )

    if not result:
        return None

    return GeoSubdivision(
        id=result.id,
        name=result.name,
        country_id=result.country_id,
    )


async def get_country_from_coordinates(
    db: AsyncSession,
    latitude: float | None,
    longitude: float | None,
) -> int | None:
    if not latitude or not longitude:
        return None

    query = """
        select country_id
        from cities
        order by (
            6371 * acos(
                cos(radians(:lat)) * cos(radians(latitude)) * cos(radians(longitude) - radians(:long)) + sin(radians(:lat)) * sin(radians(latitude))
            )
        )
        limit 1
    """

    country = await db.execute(
        text(query).params(
            lat=latitude,
            long=longitude,
        )
    )

    return next(iter([c for (c,) in country]), None)
