import random
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.crud.postings import (
    _get_matched_postings,
    create_posting,
    get_posting_matches,
    get_single_company_postings,
    update_posting,
)
from artemis.crud.preferences.companies import create_company_preference
from artemis.crud.preferences.employment_type import create_employment_type_preference
from artemis.crud.preferences.job_title import create_job_title_preference
from artemis.crud.preferences.location import (
    create_city_preference,
    create_country_preference,
    create_geo_subdivision_preference,
)
from artemis.crud.preferences.work_environment import create_work_environment_preference
from artemis.crud.users import create_user
from artemis.db.models import (
    City,
    Country,
    EmploymentType,
    GeoSubdivision,
    JobField,
    JobTitle,
    Posting,
    PreferenceFavoriteIgnore,
    User,
    WorkEnvironment,
)
from artemis.types.internal.crud.companies import CompanyDoNotUseOnFrontEnd
from artemis.types.internal.crud.postings import PostingCreate, PostingUpdate
from artemis.types.internal.crud.preferences import UserPreferencesSchema
from artemis.types.internal.crud.auth import UserRegistration


@pytest_asyncio.fixture
async def user_1(
    session: AsyncSession,
    usa: Country,
    massachusetts: GeoSubdivision,
    new_york_state: GeoSubdivision,
    boston: City,
    software_engineer: JobTitle,
    fulltime: EmploymentType,
    hybrid: WorkEnvironment,
) -> User:
    user = await create_user(
        db=session,
        registration=UserRegistration(
            first_name="foo", email="foo", password="password123"
        ),
    )

    await create_job_title_preference(
        db=session, user_id=user.id, job_title_id=software_engineer.job_title_id
    )

    await create_country_preference(db=session, user_id=user.id, country_id=usa.id)

    await create_geo_subdivision_preference(
        db=session, user_id=user.id, geo_subdivision_id=massachusetts.id
    )

    await create_geo_subdivision_preference(
        db=session, user_id=user.id, geo_subdivision_id=new_york_state.id
    )

    await create_city_preference(db=session, user_id=user.id, city_id=boston.id)

    await create_employment_type_preference(
        db=session, user_id=user.id, employment_type_id=fulltime.id
    )

    await create_work_environment_preference(
        db=session, user_id=user.id, work_environment_id=hybrid.id
    )

    return user


@pytest_asyncio.fixture
async def user_2(
    session: AsyncSession,
    usa: Country,
    massachusetts: GeoSubdivision,
    boston: City,
    fulltime: EmploymentType,
    hybrid: WorkEnvironment,
) -> User:
    user = await create_user(
        db=session,
        registration=UserRegistration(
            first_name="bar", email="bar", password="password123"
        ),
    )

    await create_country_preference(db=session, user_id=user.id, country_id=usa.id)

    await create_geo_subdivision_preference(
        db=session, user_id=user.id, geo_subdivision_id=massachusetts.id
    )

    await create_city_preference(db=session, user_id=user.id, city_id=boston.id)

    await create_employment_type_preference(
        db=session, user_id=user.id, employment_type_id=fulltime.id
    )

    await create_work_environment_preference(
        db=session, user_id=user.id, work_environment_id=hybrid.id
    )

    return user


@pytest_asyncio.fixture
async def user_3(
    session: AsyncSession,
    usa: Country,
    massachusetts: GeoSubdivision,
    software_engineer: JobTitle,
    fulltime: EmploymentType,
    hybrid: WorkEnvironment,
) -> User:
    user = await create_user(
        db=session,
        registration=UserRegistration(
            first_name="baz", email="baz", password="password123"
        ),
    )

    await create_country_preference(db=session, user_id=user.id, country_id=usa.id)

    await create_geo_subdivision_preference(
        db=session, user_id=user.id, geo_subdivision_id=massachusetts.id
    )

    await create_job_title_preference(
        db=session, user_id=user.id, job_title_id=software_engineer.job_title_id
    )

    await create_employment_type_preference(
        db=session, user_id=user.id, employment_type_id=fulltime.id
    )

    await create_work_environment_preference(
        db=session, user_id=user.id, work_environment_id=hybrid.id
    )

    return user


@pytest_asyncio.fixture
async def user_4(
    session: AsyncSession,
    usa: Country,
    massachusetts: GeoSubdivision,
    new_york_state: GeoSubdivision,
    boston: City,
    remote: WorkEnvironment,
    onsite: WorkEnvironment,
    hybrid: WorkEnvironment,
    software_engineer: JobTitle,
    fulltime: EmploymentType,
) -> User:
    user = await create_user(
        db=session,
        registration=UserRegistration(
            first_name="qux", email="qux", password="password123"
        ),
    )

    await create_country_preference(db=session, user_id=user.id, country_id=usa.id)

    await create_geo_subdivision_preference(
        db=session, user_id=user.id, geo_subdivision_id=massachusetts.id
    )

    await create_geo_subdivision_preference(
        db=session, user_id=user.id, geo_subdivision_id=new_york_state.id
    )

    await create_city_preference(db=session, user_id=user.id, city_id=boston.id)

    await create_work_environment_preference(
        db=session, user_id=user.id, work_environment_id=remote.id
    )
    await create_work_environment_preference(
        db=session, user_id=user.id, work_environment_id=hybrid.id
    )
    await create_work_environment_preference(
        db=session, user_id=user.id, work_environment_id=onsite.id
    )

    await create_job_title_preference(
        db=session, user_id=user.id, job_title_id=software_engineer.job_title_id
    )

    await create_employment_type_preference(
        db=session, user_id=user.id, employment_type_id=fulltime.id
    )

    return user


@pytest_asyncio.fixture
async def user_6(
    session: AsyncSession,
    usa: Country,
    massachusetts: GeoSubdivision,
    new_york_state: GeoSubdivision,
    boston: City,
    deerfield: City,
    remote: WorkEnvironment,
    onsite: WorkEnvironment,
    hybrid: WorkEnvironment,
    software_engineer: JobTitle,
    fulltime: EmploymentType,
) -> User:
    user = await create_user(
        db=session,
        registration=UserRegistration(
            first_name="qux", email="user6", password="password123"
        ),
    )

    await create_country_preference(db=session, user_id=user.id, country_id=usa.id)

    await create_geo_subdivision_preference(
        db=session, user_id=user.id, geo_subdivision_id=massachusetts.id
    )

    await create_geo_subdivision_preference(
        db=session, user_id=user.id, geo_subdivision_id=new_york_state.id
    )

    await create_city_preference(db=session, user_id=user.id, city_id=boston.id)

    await create_city_preference(db=session, user_id=user.id, city_id=deerfield.id)

    await create_work_environment_preference(
        db=session, user_id=user.id, work_environment_id=remote.id
    )
    await create_work_environment_preference(
        db=session, user_id=user.id, work_environment_id=hybrid.id
    )
    await create_work_environment_preference(
        db=session, user_id=user.id, work_environment_id=onsite.id
    )

    await create_job_title_preference(
        db=session, user_id=user.id, job_title_id=software_engineer.job_title_id
    )

    await create_employment_type_preference(
        db=session, user_id=user.id, employment_type_id=fulltime.id
    )

    return user


@pytest_asyncio.fixture
async def user_5(
    session: AsyncSession,
    usa: Country,
    boston: City,
    hybrid: WorkEnvironment,
    software_engineer: JobTitle,
    fulltime: EmploymentType,
) -> User:
    user = await create_user(
        db=session,
        registration=UserRegistration(
            first_name="qux", email="user5", password="password123"
        ),
    )

    await create_country_preference(db=session, user_id=user.id, country_id=usa.id)

    await create_city_preference(db=session, user_id=user.id, city_id=boston.id)

    await create_job_title_preference(
        db=session, user_id=user.id, job_title_id=software_engineer.job_title_id
    )

    await create_employment_type_preference(
        db=session, user_id=user.id, employment_type_id=fulltime.id
    )

    await create_work_environment_preference(
        db=session, user_id=user.id, work_environment_id=hybrid.id
    )

    return user


def gen_link_href() -> str:
    return f"https://boards.greenhouse.io/strava/{uuid4()}"


def build_user_preferences(
    user_id: UUID,
    country_id: UUID,
    title_synonyms: list[UUID],
    employment_types: list[UUID],
    work_environments: list[UUID],
    boost_words: list[str] | None = None,
    penalize_words: list[str] | None = None,
    location: list[dict] | None = None,
    favorite_companies: list[UUID] | None = None,
    excluded_companies: list[UUID] | None = None,
    minimum_salary: int | None = None,
    minimum_years_of_experience: int = 0,
    maximum_years_of_experience: int = 100,
    wants_remote: bool = False,
    applications: list[dict] | None = None,
) -> UserPreferencesSchema:
    """Helper to build UserPreferencesSchema for tests."""
    return UserPreferencesSchema(
        user_id=user_id,
        country_id=country_id,
        boost_words=boost_words or [],
        penalize_words=penalize_words or [],
        location=location or [],
        title_synonyms=title_synonyms,
        employment_types=employment_types,
        work_environments=work_environments,
        favorite_companies=favorite_companies or [],
        excluded_companies=excluded_companies or [],
        minimum_salary=minimum_salary,
        minimum_years_of_experience=minimum_years_of_experience,
        maximum_years_of_experience=maximum_years_of_experience,
        wants_remote=wants_remote,
        applications=applications or [],
    )


@pytest.mark.asyncio()
async def test_location_filters(
    session: AsyncSession,
    strava: CompanyDoNotUseOnFrontEnd,
    boston: City,
    nyc: City,
    cambridge: City,
    worcester: City,
    albany: City,
    deerfield: City,
    user_1: User,
    user_2: User,
    user_3: User,
    user_4: User,
    user_6: User,
    hybrid: WorkEnvironment,
    remote: WorkEnvironment,
    software_engineer: JobTitle,
    fulltime: EmploymentType,
) -> None:
    jobs = [
        await create_posting(
            db=session,
            posting=PostingCreate(
                company_id=strava.id,
                link_text="Software Engineer",
                job_title_synonym_id=software_engineer.job_title_synonym_id,
                link_href=gen_link_href(),
                city_id=c.id,
                country_id=c.country_id,
                geo_subdivision_id=c.geo_subdivision_id,
                work_environment_id=hybrid.id,
                employment_type_id=fulltime.id,
                content__html="<p>This is a job</p>",
            ),
        )
        for c in [boston, nyc, cambridge, worcester, albany, deerfield]
    ]

    postings_1 = await get_posting_matches(
        db=session,
        user_id=user_1.id,
        limit=10_000,
        offset=0,
        status="all",
    )

    """User 1 wants to be either in New York (state) or Boston
    Since we look for cities within 50km of Boston, we should also see Cambridge,
    but not Worcester or Deerfield
    """
    assert {p.id for p in postings_1.postings} == {
        jobs[4].id,
        jobs[1].id,
        jobs[0].id,
        jobs[2].id,
    }

    postings_2 = await get_posting_matches(
        db=session,
        user_id=user_2.id,
        limit=10_000,
        offset=0,
        status="all",
    )

    """User 2 wants to be in Boston"""
    assert {p.id for p in postings_2.postings} == {
        jobs[0].id,
        jobs[2].id,
    }

    postings_3 = await get_posting_matches(
        db=session,
        user_id=user_3.id,
        limit=10_000,
        offset=0,
        status="all",
    )

    """User 3 wants to be in Massachusetts"""
    assert {p.id for p in postings_3.postings} == {
        jobs[3].id,
        jobs[2].id,
        jobs[0].id,
        jobs[5].id,
    }

    postings_4 = await get_posting_matches(
        db=session,
        user_id=user_4.id,
        limit=10_000,
        offset=0,
        status="all",
    )

    """User 4 wants to be in either Boston or New York State, and is happy with any work environment"""
    assert {p.id for p in postings_4.postings} == {
        jobs[0].id,  ## Boston
        jobs[1].id,  ## New York
        jobs[2].id,  ## Cambridge
        jobs[4].id,  ## Albany
    }

    postings_6 = await get_posting_matches(
        db=session,
        user_id=user_6.id,
        limit=10_000,
        offset=0,
        status="all",
    )

    """User 6 wants to be in either Boston, Deerfield, or New York State, and is happy with any work environment"""
    assert {p.id for p in postings_6.postings} == {
        jobs[0].id,  ## Boston
        jobs[1].id,  ## New York
        jobs[2].id,  ## Cambridge
        jobs[4].id,  ## Albany
        jobs[5].id,  ## Deerfield
    }


@pytest.mark.asyncio()
async def test_posting_field_title_filtering(
    session: AsyncSession,
    strava: CompanyDoNotUseOnFrontEnd,
    boston: City,
    user_5: User,
    hybrid: WorkEnvironment,
    remote: WorkEnvironment,
    software_engineer: JobTitle,
    frontend_engineer: JobTitle,
    graphic_designer: JobTitle,
    ux_designer: JobTitle,
    fulltime: EmploymentType,
) -> None:
    jobs = [
        await create_posting(
            db=session,
            posting=PostingCreate(
                company_id=strava.id,
                link_text="Software Engineer",
                job_title_synonym_id=title.job_title_synonym_id,
                link_href=gen_link_href(),
                city_id=boston.id,
                country_id=boston.country_id,
                geo_subdivision_id=boston.geo_subdivision_id,
                work_environment_id=hybrid.id,
                employment_type_id=fulltime.id,
                content__html="<p>This is a job</p>",
            ),
        )
        for title in [
            software_engineer,
            frontend_engineer,
            graphic_designer,
            ux_designer,
        ]
    ]

    postings = await get_posting_matches(
        db=session,
        user_id=user_5.id,
        offset=0,
        limit=10_000,
        status="all",
    )

    """User 5 to either have any design job or have a software engineer job"""
    assert {p.id for p in postings.postings} == {
        jobs[0].id,
        jobs[2].id,
        jobs[3].id,
    }


@pytest.mark.parametrize(
    "method",
    ["all", "saved"],
)
@pytest.mark.asyncio()
async def test_posting_ordering_date_opened(
    session: AsyncSession,
    strava: CompanyDoNotUseOnFrontEnd,
    boston: City,
    user_5: User,
    hybrid: WorkEnvironment,
    remote: WorkEnvironment,
    software_engineer: JobTitle,
    fulltime: EmploymentType,
    method: str,
) -> None:
    N = 10
    postings = [
        await create_posting(
            db=session,
            posting=PostingCreate(
                company_id=strava.id,
                link_text="Software Engineer",
                job_title_synonym_id=software_engineer.job_title_synonym_id,
                link_href=gen_link_href(),
                country_id=boston.country_id,
                geo_subdivision_id=boston.geo_subdivision_id,
                work_environment_id=hybrid.id,
                employment_type_id=fulltime.id,
                content__html="<p>This is a job</p>",
            ),
        )
        for _ in range(N)
    ]

    # Use recent dates to ensure they fall within existing partitions
    now = datetime.now(tz=timezone.utc)
    open_dates = {
        p.id: now - timedelta(days=random.randint(0, 6), hours=random.randint(0, 23))
        for p in postings
    }

    for posting in postings:
        await update_posting(
            db=session,
            id=posting.id,
            updates=PostingUpdate(last_opened_at=open_dates[posting.id]),
        )

    search_result = await get_posting_matches(
        db=session,
        user_id=user_5.id,
        status=method,
        limit=10_000,
        offset=0,
    )

    search_result_open_dates = [p.last_opened_at for p in search_result.postings]

    assert len(postings) == N
    assert search_result_open_dates == sorted(search_result_open_dates, reverse=True)


@pytest.mark.asyncio()
async def test_posting_ordering_favorite_companies_first(
    session: AsyncSession,
    strava: CompanyDoNotUseOnFrontEnd,
    alltrails: CompanyDoNotUseOnFrontEnd,
    boston: City,
    user_5: User,
    hybrid: WorkEnvironment,
    remote: WorkEnvironment,
    software_engineer: JobTitle,
    fulltime: EmploymentType,
) -> None:
    await create_company_preference(
        db=session,
        company_id=alltrails.id,
        status=PreferenceFavoriteIgnore.FAVORITED,
        user_id=user_5.id,
    )

    N = 10
    postings = [
        await create_posting(
            db=session,
            posting=PostingCreate(
                company_id=strava.id if i < N // 2 else alltrails.id,
                link_text="Software Engineer",
                job_title_synonym_id=software_engineer.job_title_synonym_id,
                link_href=gen_link_href(),
                city_id=boston.id,
                country_id=boston.country_id,
                geo_subdivision_id=boston.geo_subdivision_id,
                work_environment_id=hybrid.id,
                employment_type_id=fulltime.id,
                content__html="<p>This is a job</p>",
            ),
        )
        for i in range(N)
    ]

    ## the first posting (Strava) should be the one that was opened last (most recently)
    # Use timezone-aware datetimes and stay within the current week
    now = datetime.now(tz=timezone.utc)
    open_dates = {p.id: now - timedelta(hours=ix) for ix, p in enumerate(postings)}

    for posting in postings:
        await update_posting(
            db=session,
            id=posting.id,
            updates=PostingUpdate(last_opened_at=open_dates[posting.id]),
        )

    search_result = await get_posting_matches(
        db=session,
        user_id=user_5.id,
        status="all",
        limit=10_000,
        offset=0,
    )

    assert len(postings) == N

    """AllTrails is a favorite company, so its postings should show up first regardless of open time"""
    assert {p.company.id for p in search_result.postings[:5]} == {alltrails.id}
    assert {p.company.id for p in search_result.postings[5:]} == {strava.id}


@pytest.mark.parametrize("limit, skip", [(10, 0), (5, 5), (5, 0), (10, 5), (0, 10)])
@pytest.mark.asyncio()
async def test_get_postings_single_company(
    session: AsyncSession,
    alltrails: CompanyDoNotUseOnFrontEnd,
    strava: CompanyDoNotUseOnFrontEnd,
    boston: City,
    hybrid: WorkEnvironment,
    software_engineer: JobTitle,
    fulltime: EmploymentType,
    limit: int,
    skip: int,
) -> None:
    N = 15
    [
        await create_posting(
            db=session,
            posting=PostingCreate(
                company_id=alltrails.id,
                link_text="Software Engineer",
                job_title_synonym_id=software_engineer.job_title_synonym_id,
                link_href=gen_link_href(),
                city_id=boston.id,
                country_id=boston.country_id,
                geo_subdivision_id=boston.geo_subdivision_id,
                work_environment_id=hybrid.id,
                employment_type_id=fulltime.id,
                content__html="<p>This is a job</p>",
            ),
        )
        for _ in range(N)
    ]

    postings = await get_single_company_postings(
        db=session,
        user_id=None,
        company_id=alltrails.id,
        limit=limit,
        offset=skip,
    )

    assert len(postings.postings) == limit
    assert (
        await get_single_company_postings(
            db=session,
            user_id=None,
            company_id=strava.id,
            limit=limit,
            offset=skip,
        )
    ).postings == []


async def generate_posting(
    db: AsyncSession,
    company_id: UUID,
    job_title_synonym_id: UUID,
    country_id: UUID,
    work_environment_id: UUID,
    employment_type_id: UUID,
    link_text: str = "Software Engineer",
    link_href: str | None = None,
    city_id: UUID | None = None,
    geo_subdivision_id: UUID | None = None,
    content__html: str = "<p>This is a job</p>",
    years_of_experience: int | None = None,
    salary__minimum: int | None = None,
    salary__maximum: int | None = None,
) -> Posting:
    return await create_posting(
        db=db,
        posting=PostingCreate(
            company_id=company_id,
            link_text=link_text,
            job_title_synonym_id=job_title_synonym_id,
            link_href=link_href or gen_link_href(),
            city_id=city_id,
            country_id=country_id,
            geo_subdivision_id=geo_subdivision_id,
            work_environment_id=work_environment_id,
            employment_type_id=employment_type_id,
            content__html=content__html,
            years_of_experience=years_of_experience,
            salary__minimum=salary__minimum,
            salary__maximum=salary__maximum,
        ),
    )


@pytest.mark.asyncio()
async def test_years_of_experience_filters(
    session: AsyncSession,
    alltrails: CompanyDoNotUseOnFrontEnd,
    usa: Country,
    software_engineer: JobTitle,
    fulltime: EmploymentType,
    hybrid: WorkEnvironment,
) -> None:
    yoes = [0, 2, 3, 5, 6, 10]

    postings = [
        await generate_posting(
            db=session,
            company_id=alltrails.id,
            years_of_experience=yoe,
            job_title_synonym_id=software_engineer.job_title_synonym_id,
            work_environment_id=hybrid.id,
            employment_type_id=fulltime.id,
            country_id=usa.id,
        )
        for yoe in yoes
    ]

    postings_to_include = [p.id for p in postings if p.years_of_experience in [2, 3, 5]]

    # Build preferences with specific years of experience constraints
    prefs = build_user_preferences(
        user_id=uuid4(),
        country_id=usa.id,
        title_synonyms=[software_engineer.job_title_synonym_id],
        employment_types=[fulltime.id],
        work_environments=[hybrid.id],
        minimum_years_of_experience=2,
        maximum_years_of_experience=5,
    )

    postings_result, _ = await _get_matched_postings(
        db=session,
        user_preferences=prefs,
        limit=10_000,
        offset=0,
    )

    assert {p.id for p in postings_result} == set(postings_to_include)


@pytest.mark.asyncio()
async def test_company_exlusion(
    session: AsyncSession,
    alltrails: CompanyDoNotUseOnFrontEnd,
    strava: CompanyDoNotUseOnFrontEnd,
    usa: Country,
    software_engineer: JobTitle,
    fulltime: EmploymentType,
    hybrid: WorkEnvironment,
) -> None:
    postings = [
        await generate_posting(
            db=session,
            company_id=company.id,
            job_title_synonym_id=software_engineer.job_title_synonym_id,
            work_environment_id=hybrid.id,
            employment_type_id=fulltime.id,
            country_id=usa.id,
        )
        for company in [alltrails, strava]
    ]

    postings_to_include = [p.id for p in postings if p.company_id == alltrails.id]

    # Build preferences with Strava excluded
    prefs = build_user_preferences(
        user_id=uuid4(),
        country_id=usa.id,
        title_synonyms=[software_engineer.job_title_synonym_id],
        employment_types=[fulltime.id],
        work_environments=[hybrid.id],
        excluded_companies=[strava.id],
    )

    postings_result, _ = await _get_matched_postings(
        db=session,
        user_preferences=prefs,
        limit=10_000,
        offset=0,
    )

    assert {p.id for p in postings_result} == set(postings_to_include)


@pytest.mark.asyncio()
async def test_minimum_salary_including_missing(
    session: AsyncSession,
    alltrails: CompanyDoNotUseOnFrontEnd,
    usa: Country,
    software_engineer: JobTitle,
    fulltime: EmploymentType,
    hybrid: WorkEnvironment,
) -> None:
    salary_ranges = {
        "too_low": (0, 50_000),
        "just_right": (50_000, 100_000),
        "too_high_should_include": (100_000, 150_000),
        "missing_lower_bound": (None, 100_000),
        "missing_upper_bound": (100_000, None),
        "missing_both": (None, None),
    }

    postings = {
        key: await generate_posting(
            db=session,
            company_id=alltrails.id,
            salary__minimum=minimum,
            salary__maximum=maximum,
            job_title_synonym_id=software_engineer.job_title_synonym_id,
            work_environment_id=hybrid.id,
            employment_type_id=fulltime.id,
            country_id=usa.id,
        )
        for key, (minimum, maximum) in salary_ranges.items()
    }

    postings_to_include = [
        p.id
        for k, p in postings.items()
        if k
        in [
            "just_right",
            "too_high_should_include",
            "missing_lower_bound",
            "missing_upper_bound",
            "missing_both",
        ]
    ]

    # Build preferences with minimum salary of 95k
    # Note: API always includes jobs without salary (NULL salary__maximum)
    prefs = build_user_preferences(
        user_id=uuid4(),
        country_id=usa.id,
        title_synonyms=[software_engineer.job_title_synonym_id],
        employment_types=[fulltime.id],
        work_environments=[hybrid.id],
        minimum_salary=95_000,
    )

    postings_result, _ = await _get_matched_postings(
        db=session,
        user_preferences=prefs,
        limit=10_000,
        offset=0,
    )

    assert {p.id for p in postings_result} == set(postings_to_include)


@pytest.mark.asyncio()
async def test_minimum_salary_excluding_missing(
    session: AsyncSession,
    alltrails: CompanyDoNotUseOnFrontEnd,
    usa: Country,
    software_engineer: JobTitle,
    fulltime: EmploymentType,
    hybrid: WorkEnvironment,
) -> None:
    """Test that verifies salary filtering behavior.

    Note: The new API always includes jobs with NULL salary__maximum when filtering
    by minimum salary, unlike the old OpenSearch implementation which had a
    show_jobs_without_salary parameter.
    """
    salary_ranges = {
        "too_low": (0, 50_000),
        "just_right": (50_000, 100_000),
        "too_high_should_include": (100_000, 150_000),
        "missing_lower_bound": (None, 100_000),
        "missing_upper_bound": (100_000, None),
        "missing_both": (None, None),
    }

    postings = {
        key: await generate_posting(
            db=session,
            company_id=alltrails.id,
            salary__minimum=minimum,
            salary__maximum=maximum,
            job_title_synonym_id=software_engineer.job_title_synonym_id,
            work_environment_id=hybrid.id,
            employment_type_id=fulltime.id,
            country_id=usa.id,
        )
        for key, (minimum, maximum) in salary_ranges.items()
    }

    # New API always includes jobs with missing salary info
    postings_to_include = [
        p.id
        for k, p in postings.items()
        if k
        in [
            "just_right",
            "too_high_should_include",
            "missing_lower_bound",
            "missing_upper_bound",
            "missing_both",  # This is included in new API
        ]
    ]

    prefs = build_user_preferences(
        user_id=uuid4(),
        country_id=usa.id,
        title_synonyms=[software_engineer.job_title_synonym_id],
        employment_types=[fulltime.id],
        work_environments=[hybrid.id],
        minimum_salary=95_000,
    )

    postings_result, _ = await _get_matched_postings(
        db=session,
        user_preferences=prefs,
        limit=10_000,
        offset=0,
    )

    assert {p.id for p in postings_result} == set(postings_to_include)


@pytest.mark.asyncio()
async def test_excluded_keywords(
    session: AsyncSession,
    alltrails: CompanyDoNotUseOnFrontEnd,
    usa: Country,
    software_engineer: JobTitle,
    fulltime: EmploymentType,
    hybrid: WorkEnvironment,
) -> None:
    postings = {
        key: await generate_posting(
            db=session,
            company_id=alltrails.id,
            link_text=f"Software Engineer {key}",
            job_title_synonym_id=software_engineer.job_title_synonym_id,
            work_environment_id=hybrid.id,
            employment_type_id=fulltime.id,
            country_id=usa.id,
        )
        for key in ["foo", "bar", "baz", "qux"]
    }

    excluded_keywords = ["foo", "baz"]
    postings_to_include = [
        p.id for k, p in postings.items() if k not in excluded_keywords
    ]

    # Build preferences with excluded keywords
    prefs = build_user_preferences(
        user_id=uuid4(),
        country_id=usa.id,
        title_synonyms=[software_engineer.job_title_synonym_id],
        employment_types=[fulltime.id],
        work_environments=[hybrid.id],
        penalize_words=excluded_keywords,
    )

    postings_result, _ = await _get_matched_postings(
        db=session,
        user_preferences=prefs,
        limit=10_000,
        offset=0,
    )

    assert {p.id for p in postings_result} == set(postings_to_include)


@pytest.mark.asyncio()
async def test_favorited_keywords_filter(
    session: AsyncSession,
    alltrails: CompanyDoNotUseOnFrontEnd,
    usa: Country,
    software_engineer: JobTitle,
    fulltime: EmploymentType,
    hybrid: WorkEnvironment,
) -> None:
    """Test that boost_words (favorited keywords) filter to only matching jobs."""
    postings = {
        key: await generate_posting(
            db=session,
            company_id=alltrails.id,
            link_text=f"Software Engineer - {key}",
            job_title_synonym_id=software_engineer.job_title_synonym_id,
            work_environment_id=hybrid.id,
            employment_type_id=fulltime.id,
            country_id=usa.id,
        )
        for key in ["foo", "bar", "baz", "qux"]
    }

    favorite_keywords = ["foo", "baz"]
    postings_to_include = [p.id for k, p in postings.items() if k in favorite_keywords]

    # When boost_words is provided, only jobs with those keywords in link_text are shown
    prefs = build_user_preferences(
        user_id=uuid4(),
        country_id=usa.id,
        title_synonyms=[software_engineer.job_title_synonym_id],
        employment_types=[fulltime.id],
        work_environments=[hybrid.id],
        boost_words=favorite_keywords,
    )

    postings_result, _ = await _get_matched_postings(
        db=session,
        user_preferences=prefs,
        limit=10_000,
        offset=0,
    )

    assert {p.id for p in postings_result} == set(postings_to_include)


@pytest.mark.parametrize("pref", ["foo", "Foo"])
@pytest.mark.asyncio()
async def test_keyword_case_insensitive(
    session: AsyncSession,
    alltrails: CompanyDoNotUseOnFrontEnd,
    usa: Country,
    software_engineer: JobTitle,
    fulltime: EmploymentType,
    hybrid: WorkEnvironment,
    pref: str,
) -> None:
    """Test that keyword matching is case-insensitive."""
    postings = {
        key: await generate_posting(
            db=session,
            company_id=alltrails.id,
            link_text=f"Software Engineer - {key}",
            job_title_synonym_id=software_engineer.job_title_synonym_id,
            work_environment_id=hybrid.id,
            employment_type_id=fulltime.id,
            country_id=usa.id,
        )
        for key in ["Foo", "bar", "foo Bar", "foo"]
    }

    expected_postings = {postings["Foo"].id, postings["foo Bar"].id, postings["foo"].id}
    favorite_keywords = [pref]

    # Test that both "foo" and "Foo" match all variations
    prefs = build_user_preferences(
        user_id=uuid4(),
        country_id=usa.id,
        title_synonyms=[software_engineer.job_title_synonym_id],
        employment_types=[fulltime.id],
        work_environments=[hybrid.id],
        boost_words=favorite_keywords,
    )

    postings_result, _ = await _get_matched_postings(
        db=session,
        user_preferences=prefs,
        limit=10_000,
        offset=0,
    )

    assert {p.id for p in postings_result} == expected_postings


@pytest.mark.asyncio()
async def test_posting_ordering_by_last_opened_date(
    session: AsyncSession,
    alltrails: CompanyDoNotUseOnFrontEnd,
    strava: CompanyDoNotUseOnFrontEnd,
    usa: Country,
    software_engineer: JobTitle,
    fulltime: EmploymentType,
    hybrid: WorkEnvironment,
) -> None:
    """Test that postings are ordered by last_opened_at DESC.

    Note: The old PostingSearchService had complex sorting with BEST_MATCH that could
    prioritize favorites within time buckets. The new API simply sorts by last_opened_at DESC.
    """
    N = 10
    postings = []
    for i in range(N):
        p = await generate_posting(
            db=session,
            company_id=strava.id if i < N // 2 else alltrails.id,
            link_text="Software Engineer",
            job_title_synonym_id=software_engineer.job_title_synonym_id,
            work_environment_id=hybrid.id,
            employment_type_id=fulltime.id,
            country_id=usa.id,
        )
        postings.append(p)

    # Update postings with different last_opened_at dates
    now = datetime.now(tz=timezone.utc)
    for ix, posting in enumerate(postings):
        await update_posting(
            db=session,
            id=posting.id,
            updates=PostingUpdate(last_opened_at=now - timedelta(days=ix)),
        )

    prefs = build_user_preferences(
        user_id=uuid4(),
        country_id=usa.id,
        title_synonyms=[software_engineer.job_title_synonym_id],
        employment_types=[fulltime.id],
        work_environments=[hybrid.id],
    )

    postings_result, _ = await _get_matched_postings(
        db=session,
        user_preferences=prefs,
        limit=10_000,
        offset=0,
    )

    # Verify postings are ordered by last_opened_at DESC (most recent first)
    result_dates = [p.last_opened_at for p in postings_result]
    assert result_dates == sorted(result_dates, reverse=True)
