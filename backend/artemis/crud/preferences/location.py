from uuid import UUID

from sqlalchemy import and_, delete, insert, literal_column, select
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.db.models import (
    City,
    CityPreference,
    Country,
    CountryPreference,
    GeoSubdivision,
    GeoSubdivisionPreference,
)
from artemis.db.models import User as User
from artemis.types.internal.crud.preferences import City as CitySchema
from artemis.types.internal.crud.preferences import (
    CityPreference as CityPreferenceSchema,
)
from artemis.types.internal.crud.preferences import Country as CountrySchema
from artemis.types.internal.crud.preferences import (
    CountryPreference as CountryPreferenceSchema,
)
from artemis.types.internal.crud.preferences import (
    GeoSubdivision as GeoSubdivisionSchema,
)
from artemis.types.internal.crud.preferences import (
    GeoSubdivisionPreference as GeoSubdivisionPreferenceSchema,
)


async def list_cities(
    db: AsyncSession,
    ids: list[UUID] | None = None,
    country_id: UUID | None = None,
    geo_subdivision_ids: list[UUID] | None = None,
) -> list[CitySchema]:
    base = (
        select(City)
        .join(
            GeoSubdivision, City.geo_subdivision_id == GeoSubdivision.id, isouter=True
        )
        .join(Country, City.country_id == Country.id, isouter=True)
    )

    if ids:
        base = base.filter(City.id.in_(ids))

    if country_id:
        base = base.filter(City.country_id == country_id)

    if geo_subdivision_ids:
        base = base.filter(City.geo_subdivision_id.in_(geo_subdivision_ids))

    query_result = await db.execute(
        base.with_only_columns(
            City.id.label("id"),
            GeoSubdivision.name.label("geo_subdivision_name"),
            Country.name.label("country_name"),
            City.name.label("name"),
            City.latitude.label("latitude"),
            City.longitude.label("longitude"),
            Country.id.label("country_id"),
            GeoSubdivision.id.label("geo_subdivision_id"),
            Country.iso2.label("country_iso2"),
        ).order_by(Country.name, GeoSubdivision.name, City.name)
    )

    return [
        CitySchema(
            id=x.id,
            geo_subdivision_name=x.geo_subdivision_name,
            country_name=x.country_name,
            name=x.name,
            latitude=x.latitude,
            longitude=x.longitude,
            country_id=x.country_id,
            geo_subdivision_id=x.geo_subdivision_id,
            capital=x.capital,
            population=x.population,
            simplemaps_id=x.simplemaps_id,
            country_iso2=x.country_iso2,
        )
        for x in query_result.all()
    ]


async def list_countries(
    db: AsyncSession, ids: list[UUID] | None = None
) -> list[CountrySchema]:
    base = select(Country)

    if ids:
        base = base.filter(Country.id.in_(ids))

    base = base.order_by(Country.name)

    return [
        CountrySchema(
            id=x.id,
            name=x.name,
            iso2=x.iso2,
            iso3=x.iso3,
        )
        for x in (await db.scalars(base))
    ]


async def list_geo_subdivisions(
    db: AsyncSession, ids: list[UUID] | None = None, country_id: UUID | None = None
) -> list[GeoSubdivisionSchema]:
    base = select(GeoSubdivision)

    if ids:
        base = base.filter(GeoSubdivision.id.in_(ids))

    if country_id:
        base = base.filter(
            GeoSubdivision.country_id == country_id, GeoSubdivision.name != ""
        )

    return [
        GeoSubdivisionSchema(
            id=x.id,
            name=x.name,
            country_id=x.country_id,
        )
        for x in (await db.scalars(base.order_by(GeoSubdivision.name)))
    ]


async def create_city_preference(
    db: AsyncSession, user_id: UUID, city_id: UUID
) -> None:
    await db.execute(
        insert(CityPreference).from_select(
            [
                "user_id",
                "city_id",
            ],
            (
                select(
                    literal_column(str(user_id)).label("user_id"),
                    literal_column(str(city_id)).label("city_id"),
                )
                .select_from(City)
                .filter(City.id == city_id)
                .join(GeoSubdivision, City.geo_subdivision_id == GeoSubdivision.id)
                .join(
                    GeoSubdivisionPreference,
                    and_(
                        GeoSubdivision.id
                        == GeoSubdivisionPreference.geo_subdivision_id,
                        GeoSubdivisionPreference.user_id == user_id,
                    ),
                )
            ),
        )
    )
    await db.commit()

    return None


async def get_user_city_preferences(
    db: AsyncSession, user_id: UUID
) -> list[CityPreferenceSchema]:
    return [
        CityPreferenceSchema(
            user_id=x.user_id,
            city_id=x.city_id,
        )
        for x in (
            await db.scalars(
                select(CityPreference).filter(CityPreference.user_id == user_id)
            )
        )
    ]


async def delete_city_preference(
    db: AsyncSession, user_id: UUID | None, city_id: UUID
) -> None:
    await db.execute(
        delete(CityPreference).filter(
            CityPreference.user_id == user_id,
            CityPreference.city_id == city_id,
        )
    )

    await db.commit()

    return None


async def create_country_preference(
    db: AsyncSession, user_id: UUID, country_id: UUID
) -> None:
    if not user_id:
        return None

    previous_country_preference = await db.scalar(
        select(CountryPreference).filter(CountryPreference.user_id == user_id)
    )

    if previous_country_preference:
        await delete_country_preference(
            db,
            user_id=user_id,
            country_id=previous_country_preference.country_id,
        )

    db_country_preference = CountryPreference(
        user_id=user_id,
        country_id=country_id,
    )

    db.add(db_country_preference)
    await db.commit()

    return None


async def get_user_country_preferences(
    db: AsyncSession, user_id: UUID
) -> list[CountryPreferenceSchema]:
    return [
        CountryPreferenceSchema(
            user_id=x.user_id,
            country_id=x.country_id,
        )
        for x in (
            await db.scalars(
                select(CountryPreference).filter(CountryPreference.user_id == user_id)
            )
        )
    ]


async def delete_country_preference(
    db: AsyncSession, user_id: UUID | None, country_id: UUID
) -> None:
    await db.execute(
        delete(CountryPreference).filter(
            CountryPreference.user_id == user_id,
            CountryPreference.country_id == country_id,
        )
    )
    await db.commit()

    return None


async def create_geo_subdivision_preference(
    db: AsyncSession, user_id: UUID, geo_subdivision_id: UUID
) -> None:
    await db.execute(
        insert(GeoSubdivisionPreference).from_select(
            ["user_id", "geo_subdivision_id", "country_preference_id"],
            (
                select(
                    literal_column(str(user_id)).label("user_id"),
                    literal_column(str(geo_subdivision_id)).label("geo_subdivision_id"),
                )
                .select_from(GeoSubdivision)
                .filter(GeoSubdivision.id == geo_subdivision_id)
                .join(Country, GeoSubdivision.country_id == Country.id)
                .join(
                    CountryPreference,
                    and_(
                        Country.id == CountryPreference.country_id,
                        CountryPreference.user_id == user_id,
                    ),
                )
            ),
        )
    )
    await db.commit()

    return None


async def get_user_geo_subdivision_preferences(
    db: AsyncSession, user_id: UUID
) -> list[GeoSubdivisionPreferenceSchema]:
    return [
        GeoSubdivisionPreferenceSchema(
            user_id=x.user_id,
            geo_subdivision_id=x.geo_subdivision_id,
        )
        for x in (
            await db.scalars(
                select(GeoSubdivisionPreference).filter(
                    GeoSubdivisionPreference.user_id == user_id
                )
            )
        )
    ]


async def delete_geo_subdivision_preference(
    db: AsyncSession, user_id: UUID | None, geo_subdivision_id: UUID
) -> None:
    await db.execute(
        delete(GeoSubdivisionPreference).filter(
            GeoSubdivisionPreference.user_id == user_id,
            GeoSubdivisionPreference.geo_subdivision_id == geo_subdivision_id,
        )
    )
    await db.commit()

    return None
