from random import randint
from uuid import UUID

import pytest
import pytest_asyncio
from sqlalchemy.exc import NoResultFound
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.crud.cities import create_city as _create_city
from artemis.crud.cities import create_country as _create_country
from artemis.crud.cities import create_geo_subdivision as _create_geo_subdivision
from artemis.crud.cities import (
    get_city,
    read_all_countries,
    read_all_geo_subdivisions,
    read_country_by_id,
    read_country_by_name,
    read_geo_subdivision_by_country_and_name,
    read_geo_subdivision_by_id,
)
from artemis.db.models import City, Country, GeoSubdivision
from artemis.services.location import (
    _find_country_by_city_state_pair,
    infer_city,
    infer_country,
    infer_location,
    infer_subdivision,
)


async def create_country(
    session: AsyncSession,
    name: str = "United States",
    iso2: str = "US",
    iso3: str = "USA",
) -> Country:
    return await _create_country(db=session, name=name, iso2=iso2, iso3=iso3)


async def create_geo_subdivision(
    session: AsyncSession, name: str, country_id: UUID
) -> GeoSubdivision:
    return await _create_geo_subdivision(db=session, name=name, country_id=country_id)


async def create_city(
    session: AsyncSession,
    city: str,
    country: str,
    iso2: str = "US",
    iso3: str = "USA",
    admin_name: str | None = None,
    simplemaps_id: UUID | None = None,
) -> City:
    if not simplemaps_id:
        simplemaps_id = randint(1, 1_000_000_000_000)

    existing_countries = await read_all_countries(db=session)
    existing_geo_subdivisions = await read_all_geo_subdivisions(db=session)

    if country not in [c.name for c in existing_countries]:
        db_country = await create_country(
            session=session, name=country, iso2=iso2, iso3=iso3
        )
    else:
        db_country = await read_country_by_name(db=session, name=country)

    geo_subdivision_id = None
    if (
        admin_name not in [s.name for s in existing_geo_subdivisions]
        and admin_name is not None
    ):
        _country = await read_country_by_name(db=session, name=country)

        geo_subdivision_id = (
            await create_geo_subdivision(
                session=session, name=admin_name, country_id=_country.id
            )
        ).id

    elif (
        admin_name in [s.name for s in existing_geo_subdivisions]
        and admin_name is not None
    ):
        subdivision = await read_geo_subdivision_by_country_and_name(
            db=session, country=country, name=admin_name
        )

        if subdivision:
            geo_subdivision_id = subdivision.id

    return await _create_city(
        db=session,
        name=city,
        latitude=1.0,
        longitude=1.0,
        capital=None,
        population=None,
        simplemaps_id=simplemaps_id,
        country_id=db_country.id,
        geo_subdivision_id=geo_subdivision_id,
    )


@pytest_asyncio.fixture()
async def seed(session: AsyncSession) -> None:
    await create_city(
        session=session,
        city="Los Angeles",
        country="United States",
        admin_name="California",
    )
    await create_city(
        session=session,
        city="Los Gatos",
        country="United States",
        admin_name="California",
    )
    await create_city(
        session=session,
        city="Bellevue",
        country="United States",
        admin_name="Washington",
    )
    await create_city(
        session=session,
        city="Seattle",
        country="United States",
        admin_name="Washington",
    )
    await create_city(
        session=session,
        city="Bell",
        country="United States",
        admin_name="California",
    )
    await create_city(
        session=session,
        city="Bellevue",
        country="France",
        admin_name="Île-de-France",
        iso2="FR",
        iso3="FRA",
    )
    await create_city(
        session=session,
        city="Indianapolis",
        country="United States",
        admin_name="Indiana",
    )
    await create_city(
        session=session,
        city="Columbus",
        country="United States",
        admin_name="Ohio",
    )
    await create_city(
        session=session,
        city="Columbus",
        country="United States",
        admin_name="Georgia",
    )
    await create_city(
        session=session,
        city="New York",
        country="United States",
        admin_name="New York",
        simplemaps_id=1_840_034_016,
    )
    await create_city(
        session=session, city="Chicago", country="United States", admin_name="Illinois"
    )

    await create_city(
        session=session,
        city="Bangalore",
        country="India",
        iso2="IN",
        iso3="IND",
        admin_name="Karnataka",
    )

    await create_city(
        session=session,
        city="Tbilisi",
        country="Georgia",
        iso2="GE",
        iso3="GEO",
        admin_name="Tbilisi",
    )
    await create_city(
        session=session,
        city="Indi",
        country="India",
        iso2="IN",
        iso3="IND",
        admin_name="Karnataka",
    )

    await create_city(
        session=session, city="Sao Paolo", country="Brazil", iso2="BR", iso3="BRA"
    )

    await create_city(
        session=session, city="Cali", country="Colombia", iso2="CO", iso3="COL"
    )
    await create_city(
        session=session, city="Mexico City", country="Mexico", iso2="MX", iso3="MEX"
    )
    await create_city(
        session=session, city="Mexico", country="Philippines", iso2="PL", iso3="PHL"
    )
    await create_city(
        session=session,
        city="London",
        country="United Kingdom",
        iso2="GB",
        iso3="GBR",
        admin_name="London, City of",
        simplemaps_id=1_826_645_935,
    )
    await create_city(
        session=session,
        city="London",
        country="United Kingdom",
        iso2="UK",
        iso3="GBR",
        admin_name="London, City of",
    )
    await create_city(
        session=session,
        city="London",
        country="Canada",
        iso2="CA",
        iso3="CAN",
        admin_name="Ontario",
    )
    await create_city(
        session=session,
        city="Tokyo",
        country="Japan",
        iso2="JP",
        iso3="JPN",
        admin_name="Tokyo",
    )
    await create_city(
        session=session, city="Ondo", country="Nigeria", iso2="NG", iso3="NGA"
    )
    await create_city(
        session=session, city="Tondo", country="Philippines", iso2="PH", iso3="PHL"
    )
    await create_city(
        session=session, city="Dortmund", country="Germany", iso2="DE", iso3="DEU"
    )
    await create_city(
        session=session, city="Leipzig", country="Germany", iso2="DE", iso3="DEU"
    )
    await create_city(
        session=session, city="Hamburg", country="Germany", iso2="DE", iso3="DEU"
    )
    await create_city(
        session=session, city="Munich", country="Germany", iso2="DE", iso3="DEU"
    )
    await create_city(
        session=session, city="Berlin", country="Germany", iso2="DE", iso3="DEU"
    )
    await create_city(
        session=session, city="Berlin", country="United States", admin_name="New York"
    )
    await create_city(
        session=session,
        city="Berlin",
        country="United States",
        admin_name="Connecticut",
    )
    await create_city(
        session=session,
        city="Berlin",
        country="Canada",
    )
    await create_city(
        session=session,
        city="Ada",
        country="Serbia",
        iso2="RS",
        iso3="SRB",
        admin_name="Ada",
    )


@pytest.mark.asyncio()
async def test_country_inference__country_iso_in_city_name(
    seed, session: AsyncSession
) -> None:
    assert (
        await infer_country(
            db=session, city__freetext="Los Angeles, CA, USA", country__freetext=None
        )
    ).name == "United States"

    assert (
        await infer_country(
            db=session, city__freetext="Los Angeles, CA, US", country__freetext=None
        )
    ).name == "United States"


@pytest.mark.asyncio()
async def test_los_angeles_ca_bug(seed, session: AsyncSession) -> None:
    result = await infer_location(
        db=session, city__freetext="Los Angeles, CA or Remote", country__freetext=None
    )

    assert (await get_city(db=session, city_id=result.city_id)).name == "Los Angeles"
    assert (
        result.geo_subdivision_id
        == (
            await read_geo_subdivision_by_country_and_name(
                db=session, name="California", country="United States"
            )
        ).id
    )


@pytest.mark.asyncio()
async def test_country_city_state_pair(seed, session: AsyncSession) -> None:
    result = await _find_country_by_city_state_pair(
        db=session, city="Los Angeles, CA, USA", country=None
    )

    assert result == await read_country_by_name(db=session, name="United States")


@pytest.mark.asyncio()
async def test_country_inference__country_name_is_iso(
    seed, session: AsyncSession
) -> None:
    assert (
        await infer_country(
            db=session, city__freetext="Los Angeles", country__freetext="USA"
        )
    ).name == "United States"

    assert (
        await infer_country(
            db=session, city__freetext="Los Angeles", country__freetext="US"
        )
    ).name == "United States"


@pytest.mark.asyncio()
async def test_country_inference__country_name_is_iso_but_city_is_invalid(
    seed, session: AsyncSession
) -> None:
    assert (
        await infer_country(
            db=session, city__freetext="A fake city", country__freetext="USA"
        )
    ).name == "United States"

    assert (
        await infer_country(
            db=session, city__freetext="A fake city", country__freetext=None
        )
        is None
    )

    assert (
        await infer_location(
            db=session, city__freetext="A fake city", country__freetext=None
        )
    ).country_id is None


@pytest.mark.asyncio()
async def test_country_inference__country_name_is_valid_country(
    seed, session: AsyncSession
) -> None:
    assert (
        await infer_country(
            db=session, city__freetext="Los Angeles", country__freetext="United States"
        )
    ).name == "United States"


@pytest.mark.asyncio()
async def test_country_inference__city_state_pair(seed, session: AsyncSession) -> None:
    assert (
        await infer_country(
            db=session, city__freetext="Indianapolis, IN", country__freetext="USA"
        )
    ).name == "United States"

    assert (
        await infer_country(
            db=session, city__freetext="Indianapolis, IN, USA", country__freetext="USA"
        )
    ).name == "United States"

    assert (
        await infer_country(
            db=session, city__freetext="Indianapolis, IN", country__freetext=None
        )
    ).name == "United States"


@pytest.mark.asyncio()
async def test_country_inference__non_us_country(seed, session: AsyncSession) -> None:
    assert (
        await infer_country(
            db=session,
            city__freetext="Bangalore, Karnataka, IN",
            country__freetext=None,
        )
    ).name == "India"

    assert (
        await infer_country(
            db=session,
            city__freetext="Bangalore, Karnataka, India",
            country__freetext=None,
        )
    ).name == "India"

    assert (
        await infer_country(
            db=session, city__freetext="Bangalore", country__freetext="India"
        )
    ).name == "India"

    assert (
        await infer_country(
            db=session, city__freetext="Bengaluru", country__freetext="India"
        )
    ).name == "India"

    assert (
        await infer_country(
            db=session, city__freetext="Bengaluru", country__freetext="IN"
        )
    ).name == "India"

    assert (
        await infer_country(
            db=session, city__freetext="Bengaluru", country__freetext="IND"
        )
    ).name == "India"


@pytest.mark.asyncio()
async def test_country_inference__popular_city_name(
    seed, session: AsyncSession
) -> None:
    assert (
        await infer_country(db=session, city__freetext="Berlin", country__freetext="DE")
    ).name == "Germany"
    assert (
        await infer_country(
            db=session, city__freetext="Berlin", country__freetext="DEU"
        )
    ).name == "Germany"
    assert (
        await infer_country(
            db=session, city__freetext="Berlin", country__freetext="Germany"
        )
    ).name == "Germany"

    assert (
        await infer_country(
            db=session, city__freetext="Berlin", country__freetext="USA"
        )
    ).name == "United States"

    assert (
        await infer_country(
            db=session, city__freetext="Berlin, NY", country__freetext="USA"
        )
    ).name == "United States"

    assert (
        await infer_country(
            db=session, city__freetext="Berlin, CT", country__freetext="USA"
        )
    ).name == "United States"

    assert (
        await infer_country(
            db=session, city__freetext="Berlin, NY", country__freetext="United States"
        )
    ).name == "United States"

    assert (
        await infer_country(
            db=session, city__freetext="Berlin, CT", country__freetext="United States"
        )
    ).name == "United States"

    assert (
        await infer_country(
            db=session, city__freetext="Berlin, CT", country__freetext=None
        )
    ).name == "United States"


@pytest.mark.asyncio()
async def test_city_inference__basic(seed, session: AsyncSession) -> None:
    result = await infer_city(
        db=session,
        city__freetext="Chicago",
        country=Country(name="United States"),
        subdivision=GeoSubdivision(name="Illinois"),
    )

    assert (
        await read_country_by_id(db=session, country_id=result.country_id)
    ).name == "United States"
    assert (
        await read_geo_subdivision_by_id(
            db=session, geo_subdivision_id=result.geo_subdivision_id
        )
    ).name == "Illinois"

    assert result.name == "Chicago"
    assert (
        result.geo_subdivision_id
        == (
            await read_geo_subdivision_by_country_and_name(
                db=session, name="Illinois", country="United States"
            )
        ).id
    )


@pytest.mark.asyncio()
async def test_city_inference__unique_city_state(seed, session: AsyncSession) -> None:
    result = await infer_city(
        db=session,
        city__freetext="Chicago, IL",
        country=Country(name="United States"),
        subdivision=GeoSubdivision(name="Illinois"),
    )
    assert (
        await read_country_by_id(db=session, country_id=result.country_id)
    ).name == "United States"
    assert (
        await read_geo_subdivision_by_id(
            db=session, geo_subdivision_id=result.geo_subdivision_id
        )
    ).name == "Illinois"

    assert result.name == "Chicago"
    assert (
        result.geo_subdivision_id
        == (
            await read_geo_subdivision_by_country_and_name(
                db=session, name="Illinois", country="United States"
            )
        ).id
    )


@pytest.mark.asyncio()
async def test_city_inference__non_unique_city_state(
    seed, session: AsyncSession
) -> None:
    result = await infer_city(
        db=session,
        city__freetext="Berlin, NY",
        country=Country(name="United States"),
        subdivision=GeoSubdivision(name="New York"),
    )

    assert (
        await read_country_by_id(db=session, country_id=result.country_id)
    ).name == "United States"
    assert (
        await read_geo_subdivision_by_id(
            db=session, geo_subdivision_id=result.geo_subdivision_id
        )
    ).name == "New York"

    assert result.name == "Berlin"
    assert (
        result.geo_subdivision_id
        == (
            await read_geo_subdivision_by_country_and_name(
                db=session, name="New York", country="United States"
            )
        ).id
    )


@pytest.mark.asyncio()
async def test_city_inference__non_unique_city_state_ct(
    seed, session: AsyncSession
) -> None:
    result = await infer_city(
        db=session,
        city__freetext="Berlin, CT",
        country=Country(name="United States"),
        subdivision=GeoSubdivision(name="Connecticut"),
    )

    assert (
        await read_country_by_id(db=session, country_id=result.country_id)
    ).name == "United States"
    assert (
        await read_geo_subdivision_by_id(
            db=session, geo_subdivision_id=result.geo_subdivision_id
        )
    ).name == "Connecticut"

    assert result.name == "Berlin"
    assert (
        result.geo_subdivision_id
        == (
            await read_geo_subdivision_by_country_and_name(
                db=session, name="Connecticut", country="United States"
            )
        ).id
    )


@pytest.mark.asyncio()
async def test_city_inference__international(seed, session: AsyncSession) -> None:
    result = await infer_city(
        db=session,
        city__freetext="Bangalore",
        country=Country(name="India"),
        subdivision=GeoSubdivision(name="Karnataka"),
    )

    assert (
        await read_country_by_id(db=session, country_id=result.country_id)
    ).name == "India"

    assert result.name == "Bangalore"
    assert (
        result.geo_subdivision_id
        == (
            await read_geo_subdivision_by_country_and_name(
                db=session, name="Karnataka", country="India"
            )
        ).id
    )


@pytest.mark.asyncio()
async def test_city_inference__international__fuzzy(
    seed, session: AsyncSession
) -> None:
    result = await infer_city(
        db=session,
        city__freetext="Bangalore, Karnataka",
        country=Country(name="India"),
        subdivision=None,
    )
    assert (
        await read_country_by_id(db=session, country_id=result.country_id)
    ).name == "India"

    assert result.name == "Bangalore"
    assert (
        result.geo_subdivision_id
        == (
            await read_geo_subdivision_by_country_and_name(
                db=session, name="Karnataka", country="India"
            )
        ).id
    )


@pytest.mark.asyncio()
async def test_city__bellevue(seed, session: AsyncSession) -> None:
    result = await infer_city(
        db=session,
        city__freetext="Bellevue",
        country=Country(name="United States"),
        subdivision=None,
    )

    assert (
        await read_country_by_id(db=session, country_id=result.country_id)
    ).name == "United States"
    assert (
        await read_geo_subdivision_by_id(
            db=session, geo_subdivision_id=result.geo_subdivision_id
        )
    ).name == "Washington"

    assert result.name == "Bellevue"
    assert (
        result.geo_subdivision_id
        == (
            await read_geo_subdivision_by_country_and_name(
                db=session, name="Washington", country="United States"
            )
        ).id
    )


@pytest.mark.asyncio()
async def test_city__many_cities_contained_in_state_name(
    seed, session: AsyncSession
) -> None:
    result = await infer_city(
        db=session,
        city__freetext="Los Gatos, California",
        country=Country(name="United States"),
        subdivision=None,
    )

    assert (
        await read_country_by_id(db=session, country_id=result.country_id)
    ).name == "United States"
    assert (
        await read_geo_subdivision_by_id(
            db=session, geo_subdivision_id=result.geo_subdivision_id
        )
    ).name == "California"

    assert result.name == "Los Gatos"
    assert (
        result.geo_subdivision_id
        == (
            await read_geo_subdivision_by_country_and_name(
                db=session, name="California", country="United States"
            )
        ).id
    )


@pytest.mark.asyncio()
async def test_country_in_city_name_non_us(seed, session: AsyncSession) -> None:
    result = await infer_city(
        db=session,
        city__freetext="Berlin",
        country=Country(name="Germany"),
        subdivision=None,
    )

    assert (
        await read_country_by_id(db=session, country_id=result.country_id)
    ).name == "Germany"

    assert result.name == "Berlin"


@pytest.mark.asyncio()
async def test_london_ondo(seed, session: AsyncSession) -> None:
    country = await infer_country(
        db=session, city__freetext="London, United Kingdom", country__freetext=None
    )
    result = await infer_city(
        db=session,
        city__freetext="London, United Kingdom",
        country=Country(name="United Kingdom"),
        subdivision=None,
    )

    assert country.name == "United Kingdom"

    assert (
        await read_country_by_id(db=session, country_id=result.country_id)
    ).name == "United Kingdom"

    assert result.name == "London"


@pytest.mark.asyncio()
async def test_cdmx(seed, session: AsyncSession) -> None:
    result = await infer_location(
        db=session, city__freetext="Mexico City", country__freetext=None
    )

    assert (
        await read_country_by_id(db=session, country_id=result.country_id)
    ).name == "Mexico"
    assert (await get_city(db=session, city_id=result.city_id)).name == "Mexico City"


@pytest.mark.asyncio()
async def test_london(seed, session: AsyncSession) -> None:
    result = await infer_location(
        db=session, city__freetext="London, UK", country__freetext=None
    )

    assert (
        await read_country_by_id(db=session, country_id=result.country_id)
    ).name == "United Kingdom"

    assert (await get_city(db=session, city_id=result.city_id)).name == "London"

    result = await infer_location(
        db=session, city__freetext="London, United Kingdom", country__freetext=None
    )

    assert (
        await read_country_by_id(db=session, country_id=result.country_id)
    ).name == "United Kingdom"

    assert (await get_city(db=session, city_id=result.city_id)).name == "London"


@pytest.mark.asyncio()
async def test_monomynous_cities(seed, session: AsyncSession) -> None:
    result = await infer_location(
        db=session, city__freetext="London", country__freetext=None
    )

    assert (
        await read_country_by_id(db=session, country_id=result.country_id)
    ).name == "United Kingdom"

    assert (await get_city(db=session, city_id=result.city_id)).name == "London"

    result = await infer_location(
        db=session, city__freetext="New York", country__freetext=None
    )

    assert (
        await read_country_by_id(db=session, country_id=result.country_id)
    ).name == "United States"
    assert (
        await read_geo_subdivision_by_id(
            db=session, geo_subdivision_id=result.geo_subdivision_id
        )
    ).name == "New York"

    assert (await get_city(db=session, city_id=result.city_id)).name == "New York"


@pytest.mark.asyncio()
async def test_usa_or_canada_ada_serbia(seed, session: AsyncSession) -> None:
    ## TODO: This is an edge case
    ## We should probably match both USA and Canada here
    result = await infer_location(
        db=session, city__freetext="USA or Canada", country__freetext=None
    )

    assert result.city_id is None
    assert (
        await read_country_by_id(db=session, country_id=result.country_id)
    ).name == "Canada"


@pytest.mark.asyncio()
async def test_country_is_city_name(seed, session: AsyncSession) -> None:
    result = await infer_location(
        db=session, city__freetext="India", country__freetext=None
    )

    assert result.geo_subdivision_id is None
    assert result.city_id is None
    assert (
        await read_country_by_id(db=session, country_id=result.country_id)
    ).name == "India"


@pytest.mark.asyncio()
async def test_subdivision__basic(seed, session: AsyncSession) -> None:
    result = await infer_subdivision(
        db=session, city__freetext="California", country=Country(name="United States")
    )

    assert result.name == "California"


@pytest.mark.asyncio()
async def test_subdivision__separator(seed, session: AsyncSession) -> None:
    result = await infer_subdivision(
        db=session,
        city__freetext="Los Angeles, California",
        country=Country(name="United States"),
    )

    assert result.name == "California"


@pytest.mark.asyncio()
async def test_subdivision__multi_separator(seed, session: AsyncSession) -> None:
    result = await infer_subdivision(
        db=session,
        city__freetext="Los Angeles, California, USA",
        country=Country(name="United States"),
    )

    assert result.name == "California"


@pytest.mark.asyncio()
async def test_subdivision__separator_non_us(seed, session: AsyncSession) -> None:
    result = await infer_subdivision(
        db=session, city__freetext="Bangalore, Karnataka", country=Country(name="India")
    )

    assert result.name == "Karnataka"


@pytest.mark.asyncio()
async def test_subdivision__us_abbreviation(seed, session: AsyncSession) -> None:
    result = await infer_subdivision(
        db=session,
        city__freetext="Los Angeles, CA",
        country=Country(name="United States"),
    )

    assert result.name == "California"


@pytest.mark.asyncio()
async def test_edge_case_seattle_nyc(seed, session: AsyncSession) -> None:
    result = await infer_location(
        db=session, city__freetext="SF, LA, Seattle, NYC", country__freetext="USA"
    )

    ## TODO: This is an edge case. We should probably have an array of locations for things like this
    city = await get_city(db=session, city_id=result.city_id)
    country = await read_country_by_id(db=session, country_id=result.country_id)

    assert city is None
    assert country.name == "United States"


@pytest.mark.asyncio()
async def test_country_name_is_substring(seed, session: AsyncSession) -> None:
    canada = await infer_location(
        db=session, city__freetext="Remote (Canada)", country__freetext=None
    )

    assert await get_city(db=session, city_id=canada.city_id) is None
    with pytest.raises(NoResultFound):
        await read_geo_subdivision_by_id(
            db=session, geo_subdivision_id=canada.geo_subdivision_id
        )

    assert (
        await read_country_by_id(db=session, country_id=canada.country_id)
    ).name == "Canada"

    japan = await infer_location(
        db=session, city__freetext="Japan (Remote)", country__freetext=None
    )

    assert await get_city(db=session, city_id=japan.city_id) is None
    with pytest.raises(NoResultFound):
        await read_geo_subdivision_by_id(
            db=session, geo_subdivision_id=japan.geo_subdivision_id
        )
    assert (
        await read_country_by_id(db=session, country_id=japan.country_id)
    ).name == "Japan"


@pytest.mark.asyncio()
async def test_city_name_contained_in_country_name_edge_case(
    seed, session: AsyncSession
) -> None:
    india = await infer_location(
        db=session, city__freetext="India (Remote)", country__freetext=None
    )

    assert await get_city(db=session, city_id=india.city_id) is None

    with pytest.raises(NoResultFound):
        await read_geo_subdivision_by_id(
            db=session, geo_subdivision_id=india.geo_subdivision_id
        )
    assert (
        await read_country_by_id(db=session, country_id=india.country_id)
    ).name == "India"


@pytest.mark.asyncio()
async def test_mutli_columbus_edge_case(seed, session: AsyncSession) -> None:
    columbus = await infer_location(
        db=session, city__freetext="Columbus, Ohio", country__freetext=None
    )

    assert (await get_city(db=session, city_id=columbus.city_id)).name == "Columbus"
    assert (
        await read_geo_subdivision_by_id(
            db=session, geo_subdivision_id=columbus.geo_subdivision_id
        )
    ).name == "Ohio"
    assert (
        await read_country_by_id(db=session, country_id=columbus.country_id)
    ).name == "United States"


@pytest.mark.asyncio()
async def test_us_abbreviation_country(seed, session: AsyncSession) -> None:
    assert (
        await infer_country(
            db=session, city__freetext="Remote, U.S.", country__freetext=None
        )
    ).iso2 == "US"

    assert (
        await infer_country(
            db=session, city__freetext=None, country__freetext="Remote, U.S."
        )
    ).iso2 == "US"
