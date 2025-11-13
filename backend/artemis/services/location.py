from __future__ import annotations

import re
from typing import Sequence
from uuid import UUID

from sqlalchemy import and_, func, literal, not_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.common.asyncio import acache
from artemis.crud.cities import (
    create_base_city_query,
    read_country_by_id,
    read_geo_subdivision_by_id,
    validate_cities,
    validate_city,
)
from artemis.db.models import City as CityModel
from artemis.db.models import Country as CountryModel
from artemis.db.models import GeoSubdivision as GeoSubdivisionModel
from artemis.types.internal.crud.preferences import City, Country, GeoSubdivision
from artemis.types.shared import BaseModel


class InferredLocation(BaseModel):
    country_id: UUID | None = None
    geo_subdivision_id: UUID | None = None
    city_id: UUID | None = None


@acache()
async def _find_city_exact_match_in_db(
    db: AsyncSession, city: str | None, country: str | None
) -> City | None:
    if not city:
        return None

    base = create_base_city_query().filter(func.lower(CityModel.name) == city.lower())

    cities = validate_cities((await db.execute(base)).all())

    count = len(cities)

    if count == 1:
        return cities[0]
    elif count > 1 and country:
        base = base.filter(func.lower(CountryModel.name) == country.lower())

        including_country = validate_cities((await db.execute(base)).all())

        if len(including_country) == 1:
            return including_country[0]

    return None


def _validate_country(country: CountryModel) -> Country:
    return Country(
        id=country.id,
        name=country.name,
        iso2=country.iso2,
        iso3=country.iso3,
    )


def validate_country(country: CountryModel | None) -> Country | None:
    if not country:
        return None

    return _validate_country(country)


def validate_countries(countries: Sequence[CountryModel]) -> list[Country]:
    return [_validate_country(country) for country in countries]


@acache()
async def fetch_countries_by_city_name(
    db: AsyncSession, name: str
) -> Sequence[Country]:
    countries = (
        await db.scalars(
            select(CountryModel)
            .join(CityModel, CityModel.country_id == CountryModel.id)
            .filter(func.lower(CityModel.name) == name.lower())
        )
    ).all()

    return validate_countries(countries)


@acache()
async def _find_city_exact_match_in_db_for_country(
    db: AsyncSession, city: str | None, country: str | None
) -> Country | None:
    if not city:
        return None

    countries = await fetch_countries_by_city_name(db, name=city)

    if len(countries) == 1:
        return next(iter(countries))
    elif len(countries) > 1 and country:
        including_country = [c for c in countries if c.name.lower() == country.lower()]

        if len(including_country) == 1:
            return next(iter(including_country))

    return None


@acache()
async def fetch_unique_country_matches(
    db: AsyncSession, name: str
) -> Sequence[Country]:
    sq = (
        select(CountryModel.name.distinct())
        .filter(func.lower(CountryModel.name) == name.lower())
        .scalar_subquery()
    )

    countries = (
        await db.scalars(
            select(CountryModel).filter(
                CountryModel.name.in_(sq),
            )
        )
    ).all()

    return validate_countries(countries)


@acache()
async def _find_country_exact_match_in_db(
    db: AsyncSession, country: str | None
) -> Country | None:
    if not country:
        return None

    unique_country_matches = await fetch_unique_country_matches(db, name=country)

    if len(unique_country_matches) == 1:
        return next(iter(unique_country_matches))

    return None


@acache()
async def _find_iso_exact_match_in_db(
    db: AsyncSession, country: str | None
) -> Country | None:
    if not country:
        return None

    ## Hack fix for mapping UK -> GB
    if country == "UK":
        country = "GB"

    result = await db.scalar(
        select(CountryModel).filter(
            or_(
                func.lower(CountryModel.iso2) == country.lower(),
                func.lower(CountryModel.iso3) == country.lower(),
            )
        )
    )

    return validate_country(result)


@acache()
async def _find_city_is_country(db: AsyncSession, city: str | None) -> Country | None:
    if not city:
        return None

    result = await db.scalar(
        select(CountryModel).filter(
            func.lower(CountryModel.name) == city.lower(),
        )
    )

    return validate_country(result)


@acache()
async def _find_city_exactly_matches_country(
    db: AsyncSession, city: str | None, country: str | None
) -> Country | None:
    """This method matches cases where the city is the name of a country, such as
    `United States`, and the country is null"""
    if not city:
        return None

    if country:
        return None

    results = (
        await db.scalars(
            select(CountryModel).filter(
                or_(
                    func.lower(CountryModel.name) == city.lower(),
                    func.lower(CountryModel.iso2) == city.lower(),
                    func.lower(CountryModel.iso3) == city.lower(),
                )
            )
        )
    ).all()

    countries = validate_countries(results)

    if len(countries) == 1:
        return next(iter(countries))

    return None


@acache()
async def _find_country_by_city_state_pair(
    db: AsyncSession, city: str | None, country: str | None
) -> Country | None:
    """
    Infer countries by state presence. For instance, Berlin, Germany vs. Berlin, NY, USA. Berlin, NY with
    no country should match New York, USA.
    """
    if not city:
        return None

    country_exact_match = await _find_country_exact_match_in_db(db, country=country)

    iso_exact_match = await _find_iso_exact_match_in_db(db, country=country)

    if country_exact_match:
        return country_exact_match

    if iso_exact_match:
        return iso_exact_match

    if " or " in city:
        options = [
            await _find_country_by_city_state_pair(db, city=x, country=country)
            for x in city.split(" or ")
        ]

        for option in options:
            if not option:
                continue
            exact_match = await _find_country_exact_match_in_db(db, country=option.name)

            if exact_match:
                return exact_match

    if not ("," in city or ";" in city) or " or " in city:
        return None

    ## At this point, there's either no city provided, or the country doesn't exactly match
    ## a country in the db by either name or ISO.

    ## Replace state codes with longnames
    if any(
        [abbr in city for abbr in _US_STATE_CODE_TO_LONGNAME.keys()]
        + [name.lower() in city.lower() for name in _US_STATE_CODE_TO_LONGNAME.values()]
        + [
            usa.lower() in city.lower()
            for usa in ["United States", "United States of America", "USA"]
        ]
    ):
        for abbr in _US_STATE_CODE_TO_LONGNAME.keys():
            if (
                f", {abbr}" in city
                or f",{abbr}" in city
                or f"; {abbr}" in city
                or f";{abbr}" in city
            ):
                city = city.replace(abbr, _US_STATE_CODE_TO_LONGNAME[abbr])

        distinct_countries_with_matching_city = (
            await db.scalars(
                select(CountryModel.name)
                .join(CityModel, CityModel.country_id == CountryModel.id)
                .join(
                    GeoSubdivisionModel,
                    CityModel.geo_subdivision_id == GeoSubdivisionModel.id,
                )
                .filter(
                    literal(city.lower()).contains(func.lower(CityModel.name)),
                    literal(city.lower()).contains(
                        func.lower(GeoSubdivisionModel.name)
                    ),
                )
                .distinct()
            )
        ).all()

        ## If we only find one country that has the city in it, return the matching record
        if len(distinct_countries_with_matching_city) == 1:
            result = await db.scalar(
                select(CountryModel).filter(
                    CountryModel.name == distinct_countries_with_matching_city[0],
                )
            )

            return validate_country(result)
        elif len(distinct_countries_with_matching_city) > 1:
            us_state_abbrs = list(_US_STATE_CODE_TO_LONGNAME.keys())
            us_state_names = list(_US_STATE_CODE_TO_LONGNAME.values())

            matching_state_longnames = [
                _US_STATE_CODE_TO_LONGNAME[abbr]
                for abbr in us_state_abbrs
                if abbr in city
            ] + [name for name in us_state_names if name in city]

            ## If the US is one of the matching countries, look for matching states in the city name
            ## For instance, Berlin, NY should match New York, USA, not Germany.
            ## So we first look up Berlin and find that the US is one of the countries it matches,
            ## and then we try to look up NY. If we find an exact match for either "NY" or "New York"
            ## and Berlin is a city in that state, then we return Berlin, NY, USA
            if (
                "United States" in distinct_countries_with_matching_city
                and len(matching_state_longnames) == 1
            ):
                ctry = await db.scalar(
                    select(CountryModel)
                    .join(CityModel, CityModel.country_id == CountryModel.id)
                    .join(
                        GeoSubdivisionModel,
                        CityModel.geo_subdivision_id == GeoSubdivisionModel.id,
                    )
                    .filter(
                        literal(city.lower()).contains(func.lower(CityModel.name)),
                        GeoSubdivisionModel.name == matching_state_longnames[0],
                    )
                )

                return validate_country(ctry)

    return None


@acache()
async def _find_if_iso_in_country_name(
    db: AsyncSession, country: str | None
) -> Country | None:
    """
    Check if the country name contains an ISO.
    For instance, California, USA would match "USA"
    and be mapped to the US
    """
    if not country:
        return None

    country = re.sub("[^a-zA-Z ]", "", country)

    base = (
        await db.scalars(
            select(CountryModel).filter(
                or_(
                    literal(country).contains(CountryModel.iso2),
                    literal(country).contains(CountryModel.iso3),
                )
            )
        )
    ).all()

    countries = validate_countries(base)

    if len(countries) == 1:
        return next(iter(countries))

    return None


@acache()
async def _find_country_contained_in_city_name(
    db: AsyncSession, city: str | None
) -> Country | None:
    if not city:
        return None

    result = validate_countries(
        (
            await db.scalars(
                select(CountryModel).filter(literal(city).contains(CountryModel.name))
            )
        ).all()
    )

    if len(result) == 1:
        return next(iter(result))

    return None


@acache()
async def _find_if_iso_in_city_name(
    db: AsyncSession, city: str | None
) -> Country | None:
    """
    Check if the city name contains an ISO.
    For instance, a city of "Los Angeles, California, USA"
    would match "USA" and be mapped to the US
    """

    if not city:
        return None

    delimiters = [",", ";", "-"]
    for delimiter in delimiters:
        if delimiter in city:
            """
            If there are any of above delims in the city, assume the last
            delim-separated element is the country
            """
            inferred_country_component = city.split(delimiter)[-1].strip()

            country_exact_match = await _find_country_exact_match_in_db(
                db, country=inferred_country_component
            )
            iso_exact_match = await _find_iso_exact_match_in_db(
                db, country=inferred_country_component
            )

            if country_exact_match:
                return country_exact_match
            elif iso_exact_match:
                return iso_exact_match

    base = validate_countries(
        (
            await db.scalars(
                select(CountryModel)
                .join(CityModel, CityModel.country_id == CountryModel.id)
                .filter(
                    or_(
                        and_(
                            literal(city).contains(CountryModel.iso2),
                            literal(city.lower()).contains(func.lower(CityModel.name)),
                        ),
                        and_(
                            literal(city).contains(CountryModel.iso3),
                            literal(city.lower()).contains(func.lower(CityModel.name)),
                        ),
                    )
                )
            )
        ).all()
    )

    if len(base) == 1:
        return next(iter(base))

    if "u.s." in city.lower().split() or "u.s.a." in city.lower().split():
        us = await db.scalar(select(CountryModel).filter(CountryModel.iso2 == "US"))

        return validate_country(us)

    return None


@acache()
async def _infer_city_from_city_and_country(
    db: AsyncSession, city: str | None, country: str | None
) -> City | None:
    if not city or not country:
        return None

    delimiters = [",", ";", "-"]
    for delim in delimiters:
        if delim in city:
            split = city.split(delim)
            city = ",".join(split[:-1]).strip()

    base = create_base_city_query().filter(
        CountryModel.name == country,
        func.lower(CityModel.name) == city.lower(),
    )

    r = validate_cities((await db.execute(base)).all())

    if len(r) == 1:
        return r[0]

    ## If everything is unique here, just grab the first one
    ## ordered by the simplemaps id.
    ## The reason for this is to (e.g.) map London, UK to London, GB
    ## without breaking anything else.
    ## There are two london records in the db -- one with ISO2 of UK, and one of GB
    cte = (
        base.distinct(
            CityModel.name,
            CountryModel.name,
            GeoSubdivisionModel.name,
            CityModel.latitude,
            CityModel.longitude,
        )
        .with_only_columns(CityModel)
        .cte()
    )

    result = validate_cities(
        (
            await db.execute(
                create_base_city_query().join(cte, cte.c.id == CityModel.id)
            )
        ).all()
    )

    if len(result) == 1:
        return result[0]

    return None


@acache()
async def _infer_city_from_city_state_pair(
    db: AsyncSession,
    city: str | None,
    country: str | None,
    geo_subdivision: str | None,
) -> City | None:
    """We'd run this if we don't have an exact city-country match. So imagine a case like:
    city: Bangalore, Karnataka // country: India
    city: Indianapolis, IN // country: United States
    We can't match directly on Banglaore, Karnataka or Indianapolis, IN
    because of the extra junk, so we "fuzzy" match here.
    """
    if not city or not country:
        return None

    filters = [
        CountryModel.name == country,
        literal(city.lower()).contains(func.lower(CityModel.name)),
        ## Handling an edge case where the city name is contained in the
        ## country name, e.g. Indi, India
        not_(func.lower(CountryModel.name).contains(func.lower(CityModel.name))),
    ]

    if geo_subdivision:
        filters.append(GeoSubdivisionModel.name == geo_subdivision)

    base = create_base_city_query().filter(*filters)

    result = validate_cities((await db.execute(base)).all())

    ## At this point, we either have an exact
    ## match where there's only one city in the country whose name
    ## is contained in the city name, or there are multiple
    if len(result) == 1:
        ## If there's only one, return it
        return next(iter(result))
    elif len(result) > 1:
        ## At this point, there's either no city provided, or the country doesn't exactly match
        ## a country in the db by either name or ISO.
        distinct_countries_with_matching_city = {
            c
            for c in await db.scalars(
                select(CountryModel.name)
                .join(CityModel)
                .filter(literal(city.lower()).contains(func.lower(CityModel.name)))
                .distinct()
            )
        }

        ## If we only find one country that has the city in it, return the matching record
        if len(distinct_countries_with_matching_city) == 1:
            unique_country_for_city = (
                await db.execute(
                    create_base_city_query().filter(
                        literal(city.lower()).contains(func.lower(CityModel.name))
                    )
                )
            ).first()

            return validate_city(unique_country_for_city)
        elif len(distinct_countries_with_matching_city) > 1:
            us_state_abbrs = list(_US_STATE_CODE_TO_LONGNAME.keys())
            us_state_names = list(_US_STATE_CODE_TO_LONGNAME.values())

            matching_state_longnames = [
                _US_STATE_CODE_TO_LONGNAME[abbr]
                for abbr in us_state_abbrs
                if abbr in city
            ] + [name for name in us_state_names if name in city]

            ## If the US is one of the matching countries, look for matching states in the city name
            ## For instance, Berlin, NY should match New York, USA, not Germany.
            ## So we first look up Berlin and find that the US is one of the countries it matches,
            ## and then we try to look up NY. If we find an exact match for either "NY" or "New York"
            ## and Berlin is a city in that state, then we return Berlin, NY, USA
            if (
                "United States" in distinct_countries_with_matching_city
                and len(matching_state_longnames) == 1
            ):
                us_match = (
                    await db.execute(
                        create_base_city_query().filter(
                            literal(city.lower()).contains(func.lower(CityModel.name)),
                            GeoSubdivisionModel.name == matching_state_longnames[0],
                        )
                    )
                ).first()

                return validate_city(us_match)

    return None


async def infer_country(
    db: AsyncSession,
    country__freetext: str | None,
    city__freetext: str | None,
) -> Country | None:
    city_exact_match = await _find_city_exact_match_in_db_for_country(
        db, city=city__freetext, country=country__freetext
    )

    attempts: list[Country | None] = [
        await _find_country_exact_match_in_db(db, country=country__freetext),
        await _find_iso_exact_match_in_db(db, country=country__freetext),
        await _find_city_is_country(db, city=city__freetext),
        await read_country_by_id(db, country_id=city_exact_match.id)
        if city_exact_match and city_exact_match.id
        else None,
        await _find_country_by_city_state_pair(
            db, city=city__freetext, country=country__freetext
        ),
        await _find_city_exactly_matches_country(
            db,
            city=city__freetext,
            country=country__freetext,
        ),
        await _find_country_contained_in_city_name(db, city=city__freetext),
        await _find_if_iso_in_country_name(db, country=country__freetext),
        await _find_if_iso_in_city_name(db, city=city__freetext),
    ]

    for attempt in attempts:
        if attempt:
            return attempt

    return None


def _validate_geo_subdivision(geo_subdivision: GeoSubdivisionModel) -> GeoSubdivision:
    return GeoSubdivision(
        id=geo_subdivision.id,
        name=geo_subdivision.name,
        country_id=geo_subdivision.country_id,
    )


def validate_geo_subdivision(
    geo_subdivision: GeoSubdivisionModel | None,
) -> GeoSubdivision | None:
    if not geo_subdivision:
        return None

    return _validate_geo_subdivision(geo_subdivision)


def validate_geo_subdivisions(
    geo_subdivisions: Sequence[GeoSubdivisionModel],
) -> list[GeoSubdivision]:
    return [
        _validate_geo_subdivision(geo_subdivision)
        for geo_subdivision in geo_subdivisions
    ]


@acache()
async def _find_subdivision_perfect_match(
    db: AsyncSession, city__freetext: str | None, country: Country | None
) -> GeoSubdivision | None:
    if not city__freetext or not country:
        return None

    result = await db.scalar(
        select(GeoSubdivisionModel)
        .join(CityModel, CityModel.geo_subdivision_id == GeoSubdivisionModel.id)
        .join(CountryModel, CountryModel.id == CityModel.country_id)
        .filter(
            func.lower(CountryModel.name) == country.name.lower(),
            func.lower(GeoSubdivisionModel.name) == city__freetext.lower(),
        )
    )

    return validate_geo_subdivision(result)


@acache()
async def _find_subdivision_perfect_match_after_removing_country(
    db: AsyncSession, city__freetext: str | None, country: Country | None
) -> GeoSubdivision | None:
    if not city__freetext or not country:
        return None

    city_name = city__freetext.lower().replace(country.name.lower(), "").strip()

    if not city_name:
        return None

    result = await db.scalar(
        select(GeoSubdivisionModel)
        .join(CityModel, CityModel.geo_subdivision_id == GeoSubdivisionModel.id)
        .join(CountryModel, CountryModel.id == CityModel.country_id)
        .filter(
            func.lower(CountryModel.name) == country.name.lower(),
            func.lower(GeoSubdivisionModel.name) == city_name,
        )
    )

    return validate_geo_subdivision(result)


@acache()
async def _find_subdivision_match_split_at_separator(
    db: AsyncSession, city__freetext: str | None, country: Country | None
) -> GeoSubdivision | None:
    if not city__freetext or not country:
        return None

    if "," in city__freetext:
        attempts = [
            await _find_subdivision_match_split_at_separator(
                db,
                city__freetext=x.strip(),
                country=country,
            )
            for x in city__freetext.split(",")
        ]

        for attempt in attempts:
            if attempt:
                return attempt

    if ";" in city__freetext:
        attempts = [
            await _find_subdivision_match_split_at_separator(
                db,
                city__freetext=x.strip(),
                country=country,
            )
            for x in city__freetext.split(";")
        ]

        for attempt in attempts:
            if attempt:
                return attempt

    if "|" in city__freetext:
        attempts = [
            await _find_subdivision_match_split_at_separator(
                db,
                city__freetext=x.strip(),
                country=country,
            )
            for x in city__freetext.split("|")
        ]

        for attempt in attempts:
            if attempt:
                return attempt

    result = await db.scalar(
        select(GeoSubdivisionModel)
        .join(CityModel, CityModel.geo_subdivision_id == GeoSubdivisionModel.id)
        .join(CountryModel, CountryModel.id == CityModel.country_id)
        .filter(
            func.lower(CountryModel.name) == country.name.lower(),
            func.lower(GeoSubdivisionModel.name) == city__freetext.lower(),
        )
    )

    return validate_geo_subdivision(result)


@acache()
async def _find_subdivision_state_matches_after_replacing_abbrs(
    db: AsyncSession, city__freetext: str | None, country: Country | None
) -> GeoSubdivision | None:
    if not city__freetext or not country:
        return None

    if country.name == "United States":
        city_name = city__freetext
        for abbr in _US_STATE_CODE_TO_LONGNAME.keys():
            if (
                f", {abbr}" in city_name
                or f",{abbr}" in city_name
                or f" , {abbr}" in city_name
                or f" ,{abbr}" in city_name
                or f"; {abbr}" in city_name
                or f";{abbr}" in city_name
                or f" ; {abbr}" in city_name
                or f" ;{abbr}" in city_name
                or f" - {abbr}" in city_name
                or f"-{abbr}" in city_name
                or f" -{abbr}" in city_name
                or f" -{abbr}" in city_name
            ):
                city_name = city_name.replace(abbr, _US_STATE_CODE_TO_LONGNAME[abbr])

        result = await db.scalar(
            select(GeoSubdivisionModel)
            .join(CityModel, CityModel.geo_subdivision_id == GeoSubdivisionModel.id)
            .join(CountryModel, CountryModel.id == CityModel.country_id)
            .filter(
                func.lower(CountryModel.name) == country.name.lower(),
                literal(city_name.lower()).contains(
                    func.lower(GeoSubdivisionModel.name)
                ),
            )
        )

        return validate_geo_subdivision(result)

    return None


async def infer_subdivision(
    db: AsyncSession, city__freetext: str | None, country: Country | None
) -> GeoSubdivision | None:
    ## Once we're inferring a subdivision, we have a country
    ## If we have no country, there's nothing we can do
    if not country:
        return None

    attempts = [
        await _find_subdivision_perfect_match(
            db, city__freetext=city__freetext, country=country
        ),
        await _find_subdivision_perfect_match_after_removing_country(
            db, city__freetext=city__freetext, country=country
        ),
        await _find_subdivision_match_split_at_separator(
            db, city__freetext=city__freetext, country=country
        ),
        await _find_subdivision_state_matches_after_replacing_abbrs(
            db, city__freetext=city__freetext, country=country
        ),
    ]

    for attempt in attempts:
        if attempt:
            return attempt

    return None


@acache()
async def _find_exact_match_city_subdivision_country(
    db: AsyncSession,
    city: str | None,
    geo_subdivision: str | None,
    country: str | None,
) -> City | None:
    if not city or not geo_subdivision or not country:
        return None

    result = (
        await db.execute(
            create_base_city_query().filter(
                CityModel.name == city,
                CountryModel.name == country,
                GeoSubdivisionModel.name == geo_subdivision,
            )
        )
    ).first()

    return validate_city(result)


@acache()
async def _infer_city(
    db: AsyncSession,
    city__freetext: str | None,
    country: Country,
    subdivision: GeoSubdivision | None,
) -> City | None:
    attempts: Sequence[City | None] = [
        await _find_exact_match_city_subdivision_country(
            db,
            country=country.name,
            city=city__freetext,
            geo_subdivision=subdivision.name if subdivision else None,
        ),
        await _infer_city_from_city_and_country(
            db, country=country.name, city=city__freetext
        ),
        await _infer_city_from_city_state_pair(
            db,
            country=country.name,
            city=city__freetext,
            geo_subdivision=subdivision.name if subdivision else None,
        ),
    ]

    for attempt in attempts:
        if attempt:
            return attempt

    return None


async def infer_city(
    db: AsyncSession,
    city__freetext: str | None,
    country: Country,
    subdivision: GeoSubdivision | None,
) -> City | None:
    exactly_matching_city = await _find_city_exact_match_in_db(
        db, city=city__freetext, country=country.name
    )

    if exactly_matching_city:
        return exactly_matching_city
    else:
        inferred_city = await _infer_city(
            db,
            city__freetext=city__freetext,
            country=country,
            subdivision=subdivision,
        )

        if inferred_city:
            return inferred_city

    return None


async def infer_location(
    db: AsyncSession,
    country__freetext: str | None,
    city__freetext: str | None,
) -> InferredLocation:
    inferred_country = await infer_country(
        db,
        city__freetext=city__freetext,
        country__freetext=country__freetext,
    )

    if not inferred_country:
        return InferredLocation(country_id=None, geo_subdivision_id=None, city_id=None)

    inferred_subdivision = await infer_subdivision(
        db,
        city__freetext=city__freetext,
        country=inferred_country,
    )

    inferred_city = await infer_city(
        db,
        city__freetext=city__freetext,
        country=inferred_country,
        subdivision=inferred_subdivision if inferred_subdivision else None,
    )

    if inferred_city and inferred_city.geo_subdivision_id and not inferred_subdivision:
        inferred_subdivision = await read_geo_subdivision_by_id(
            db, geo_subdivision_id=inferred_city.geo_subdivision_id
        )

    if (
        inferred_city
        and inferred_city.geo_subdivision_id
        and inferred_subdivision
        and inferred_subdivision.id
        and inferred_city.geo_subdivision_id != inferred_subdivision.id
    ):
        inferred_subdivision = await read_geo_subdivision_by_id(
            db, geo_subdivision_id=inferred_city.geo_subdivision_id
        )

    return InferredLocation(
        country_id=inferred_country.id if inferred_country else None,
        city_id=inferred_city.id if inferred_city else None,
        geo_subdivision_id=inferred_subdivision.id if inferred_subdivision else None,
    )


_US_STATE_CODE_LONGNAME_MAPPING: list[dict[str, str]] = [
    {"name": "Alabama", "abbreviation": "AL"},
    {"name": "Alaska", "abbreviation": "AK"},
    {"name": "American Samoa", "abbreviation": "AS"},
    {"name": "Arizona", "abbreviation": "AZ"},
    {"name": "Arkansas", "abbreviation": "AR"},
    {"name": "California", "abbreviation": "CA"},
    {"name": "Colorado", "abbreviation": "CO"},
    {"name": "Connecticut", "abbreviation": "CT"},
    {"name": "Delaware", "abbreviation": "DE"},
    {"name": "District Of Columbia", "abbreviation": "DC"},
    {"name": "Federated States Of Micronesia", "abbreviation": "FM"},
    {"name": "Florida", "abbreviation": "FL"},
    {"name": "Georgia", "abbreviation": "GA"},
    {"name": "Guam", "abbreviation": "GU"},
    {"name": "Hawaii", "abbreviation": "HI"},
    {"name": "Idaho", "abbreviation": "ID"},
    {"name": "Illinois", "abbreviation": "IL"},
    {"name": "Indiana", "abbreviation": "IN"},
    {"name": "Iowa", "abbreviation": "IA"},
    {"name": "Kansas", "abbreviation": "KS"},
    {"name": "Kentucky", "abbreviation": "KY"},
    {"name": "Louisiana", "abbreviation": "LA"},
    {"name": "Maine", "abbreviation": "ME"},
    {"name": "Marshall Islands", "abbreviation": "MH"},
    {"name": "Maryland", "abbreviation": "MD"},
    {"name": "Massachusetts", "abbreviation": "MA"},
    {"name": "Michigan", "abbreviation": "MI"},
    {"name": "Minnesota", "abbreviation": "MN"},
    {"name": "Mississippi", "abbreviation": "MS"},
    {"name": "Missouri", "abbreviation": "MO"},
    {"name": "Montana", "abbreviation": "MT"},
    {"name": "Nebraska", "abbreviation": "NE"},
    {"name": "Nevada", "abbreviation": "NV"},
    {"name": "New Hampshire", "abbreviation": "NH"},
    {"name": "New Jersey", "abbreviation": "NJ"},
    {"name": "New Mexico", "abbreviation": "NM"},
    {"name": "New York", "abbreviation": "NY"},
    {"name": "North Carolina", "abbreviation": "NC"},
    {"name": "North Dakota", "abbreviation": "ND"},
    {"name": "Northern Mariana Islands", "abbreviation": "MP"},
    {"name": "Ohio", "abbreviation": "OH"},
    {"name": "Oklahoma", "abbreviation": "OK"},
    {"name": "Oregon", "abbreviation": "OR"},
    {"name": "Palau", "abbreviation": "PW"},
    {"name": "Pennsylvania", "abbreviation": "PA"},
    {"name": "Puerto Rico", "abbreviation": "PR"},
    {"name": "Rhode Island", "abbreviation": "RI"},
    {"name": "South Carolina", "abbreviation": "SC"},
    {"name": "South Dakota", "abbreviation": "SD"},
    {"name": "Tennessee", "abbreviation": "TN"},
    {"name": "Texas", "abbreviation": "TX"},
    {"name": "Utah", "abbreviation": "UT"},
    {"name": "Vermont", "abbreviation": "VT"},
    {"name": "Virgin Islands", "abbreviation": "VI"},
    {"name": "Virginia", "abbreviation": "VA"},
    {"name": "Washington", "abbreviation": "WA"},
    {"name": "West Virginia", "abbreviation": "WV"},
    {"name": "Wisconsin", "abbreviation": "WI"},
    {"name": "Wyoming", "abbreviation": "WY"},
]

_US_STATE_CODE_TO_LONGNAME: dict[str, str] = {
    record["abbreviation"]: record["name"] for record in _US_STATE_CODE_LONGNAME_MAPPING
}
