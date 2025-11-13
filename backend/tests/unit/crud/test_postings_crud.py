import random
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from opensearch_dsl import Q, Search  # type: ignore
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.crud.companies import update_company
from artemis.crud.postings import (
    create_posting,
    get_posting_matches,
    get_single_company_postings,
    update_posting,
)
from artemis.crud.preferences.companies import create_company_preference
from artemis.crud.preferences.job_title import (
    create_job_field_preference,
    create_job_title_preference,
)
from artemis.crud.preferences.keywords import create_keyword_preference
from artemis.crud.preferences.location import (
    create_city_preference,
    create_country_preference,
    create_geo_subdivision_preference,
)
from artemis.crud.preferences.work_environment import create_work_environment_preference
from artemis.crud.users import create_user, update_user
from artemis.db.models import (
    City,
    Country,
    EmploymentType,
    GeoSubdivision,
    JobField,
    JobTitle,
    Posting,
    PreferenceFavoriteIgnoreEnum,
    User,
    WorkEnvironment,
)
from artemis.hatchet.main import get_job_searches_and_postings_for_digest_email_send
from artemis.services.posting_search import PostingSearchService
from artemis.types.internal.crud.companies import (
    CompanyDoNotUseOnFrontEnd,
    CompanyUpdate,
)
from artemis.types.internal.crud.postings import (
    PostingCreate,
    PostingSortOrder,
    PostingUpdate,
)
from artemis.types.internal.crud.preferences import FieldAndTitle
from artemis.types.internal.crud.users import UserUpdate


@pytest_asyncio.fixture
async def user_1(
    session: AsyncSession,
    usa: Country,
    massachusetts: GeoSubdivision,
    nyc: City,
    boston: City,
    software_engineer: JobTitle,
) -> User:
    user = await create_user(
        db=session,
        first_name="foo",
        email="foo",
        email_frequency_days=7,
        propelauth_user_id=str(uuid4()),
    )

    await create_job_title_preference(
        db=session, user_id=user.id, job_title_id=software_engineer.job_title_id
    )

    await create_country_preference(db=session, user_id=user.id, country_id=usa.id)

    await create_geo_subdivision_preference(
        db=session, user_id=user.id, geo_subdivision_id=massachusetts.id
    )

    await create_geo_subdivision_preference(
        db=session, user_id=user.id, geo_subdivision_id=nyc.id
    )

    await create_city_preference(db=session, user_id=user.id, city_id=boston.id)

    return user


@pytest_asyncio.fixture
async def user_2(
    session: AsyncSession, usa: Country, massachusetts: GeoSubdivision, boston: City
) -> User:
    user = await create_user(
        db=session,
        first_name="bar",
        email="bar",
        email_frequency_days=7,
        propelauth_user_id=str(uuid4()),
    )

    await create_country_preference(db=session, user_id=user.id, country_id=usa.id)

    await create_geo_subdivision_preference(
        db=session, user_id=user.id, geo_subdivision_id=massachusetts.id
    )

    await create_city_preference(db=session, user_id=user.id, city_id=boston.id)

    return user


@pytest_asyncio.fixture
async def user_3(
    session: AsyncSession, usa: Country, massachusetts: GeoSubdivision
) -> User:
    user = await create_user(
        db=session,
        first_name="baz",
        email="baz",
        email_frequency_days=7,
        propelauth_user_id=str(uuid4()),
    )

    await create_country_preference(db=session, user_id=user.id, country_id=usa.id)

    await create_geo_subdivision_preference(
        db=session, user_id=user.id, geo_subdivision_id=massachusetts.id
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
    design_ux: JobField,
) -> User:
    user = await create_user(
        db=session,
        first_name="qux",
        email="qux",
        email_frequency_days=7,
        propelauth_user_id=str(uuid4()),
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

    await create_job_field_preference(
        db=session, user_id=user.id, job_field_id=software_engineer.job_field_id
    )

    await create_job_field_preference(
        db=session, user_id=user.id, job_field_id=design_ux.id
    )

    await create_job_title_preference(
        db=session, user_id=user.id, job_title_id=software_engineer.job_title_id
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
    design_ux: JobField,
) -> User:
    user = await create_user(
        db=session,
        first_name="qux",
        email="user6",
        email_frequency_days=7,
        propelauth_user_id=str(uuid4()),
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

    await create_job_field_preference(
        db=session, user_id=user.id, job_field_id=software_engineer.job_field_id
    )

    await create_job_field_preference(
        db=session, user_id=user.id, job_field_id=design_ux.id
    )

    await create_job_title_preference(
        db=session, user_id=user.id, job_title_id=software_engineer.job_title_id
    )

    return user


@pytest_asyncio.fixture
async def user_5(
    session: AsyncSession,
    usa: Country,
    massachusetts: GeoSubdivision,
    new_york_state: GeoSubdivision,
    boston: City,
    remote: WorkEnvironment,
    onsite: WorkEnvironment,
    hybrid: WorkEnvironment,
    software_engineer: JobTitle,
    design_ux: JobField,
) -> User:
    user = await create_user(
        db=session,
        first_name="qux",
        email="qux",
        email_frequency_days=7,
        propelauth_user_id=str(uuid4()),
    )

    await create_country_preference(db=session, user_id=user.id, country_id=usa.id)

    await create_city_preference(db=session, user_id=user.id, city_id=boston.id)

    await create_job_field_preference(
        db=session, user_id=user.id, job_field_id=software_engineer.job_field_id
    )

    await create_job_field_preference(
        db=session, user_id=user.id, job_field_id=design_ux.id
    )

    await create_job_title_preference(
        db=session, user_id=user.id, job_title_id=software_engineer.job_title_id
    )

    return user


def gen_link_href() -> str:
    return f"https://boards.greenhouse.io/strava/{uuid4()}"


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
    posting_search_service: PostingSearchService,
) -> None:
    jobs = [
        await create_posting(
            db=session,
            es=posting_search_service,
            posting=PostingCreate(
                company_id=strava.id,
                link_text="Software Engineer",
                job_title_synonym_id=software_engineer.job_title_synonym_id,
                link_href=gen_link_href(),
                city_id=c.id,
                country_id=c.country_id,
                geo_subdivision_id=c.geo_subdivision_id,
                work_environment_id=hybrid.id,
                content__html="<p>This is a job</p>",
            ),
        )
        for c in [boston, nyc, cambridge, worcester, albany, deerfield]
    ]

    postings_1 = await get_posting_matches(
        db=session,
        es=posting_search_service,
        user_id=user_1.id,
        limit=10_000,
        offset=0,
        status="all",
        sort_by=PostingSortOrder.BEST_MATCH,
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
        es=posting_search_service,
        user_id=user_2.id,
        limit=10_000,
        offset=0,
        status="all",
        sort_by=PostingSortOrder.BEST_MATCH,
    )

    """User 2 wants to be in Boston"""
    assert {p.id for p in postings_2.postings} == {
        jobs[0].id,
        jobs[2].id,
    }

    postings_3 = await get_posting_matches(
        db=session,
        es=posting_search_service,
        user_id=user_3.id,
        limit=10_000,
        offset=0,
        status="all",
        sort_by=PostingSortOrder.BEST_MATCH,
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
        es=posting_search_service,
        user_id=user_4.id,
        limit=10_000,
        offset=0,
        status="all",
        sort_by=PostingSortOrder.BEST_MATCH,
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
        es=posting_search_service,
        user_id=user_6.id,
        limit=10_000,
        offset=0,
        status="all",
        sort_by=PostingSortOrder.BEST_MATCH,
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
    posting_search_service: PostingSearchService,
) -> None:
    jobs = [
        await create_posting(
            db=session,
            es=posting_search_service,
            posting=PostingCreate(
                company_id=strava.id,
                link_text="Software Engineer",
                job_title_synonym_id=title.job_title_synonym_id,
                link_href=gen_link_href(),
                city_id=boston.id,
                country_id=boston.country_id,
                geo_subdivision_id=boston.geo_subdivision_id,
                work_environment_id=hybrid.id,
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
        es=posting_search_service,
        user_id=user_5.id,
        offset=0,
        limit=10_000,
        status="all",
        sort_by=PostingSortOrder.BEST_MATCH,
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
    method: str,
    posting_search_service: PostingSearchService,
) -> None:
    N = 10
    postings = [
        await create_posting(
            db=session,
            es=posting_search_service,
            posting=PostingCreate(
                company_id=strava.id,
                link_text="Software Engineer",
                job_title_synonym_id=software_engineer.job_title_synonym_id,
                link_href=gen_link_href(),
                country_id=boston.country_id,
                geo_subdivision_id=boston.geo_subdivision_id,
                work_environment_id=hybrid.id,
                content__html="<p>This is a job</p>",
            ),
        )
        for _ in range(N)
    ]

    open_dates = {
        p.id: datetime(2023, random.randint(1, 12), random.randint(1, 28))
        for p in postings
    }

    for posting in postings:
        await update_posting(
            db=session,
            es=posting_search_service,
            id=posting.id,
            updates=PostingUpdate(last_opened_at=open_dates[posting.id]),
        )

    search_result = await get_posting_matches(
        db=session,
        es=posting_search_service,
        user_id=user_5.id,
        status=method,
        limit=10_000,
        offset=0,
        sort_by=PostingSortOrder.BEST_MATCH,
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
    posting_search_service: PostingSearchService,
) -> None:
    await create_company_preference(
        db=session,
        company_id=alltrails.id,
        status=PreferenceFavoriteIgnoreEnum.FAVORITED,
        user_id=user_5.id,
    )

    N = 10
    postings = [
        await create_posting(
            db=session,
            es=posting_search_service,
            posting=PostingCreate(
                company_id=strava.id if i < N // 2 else alltrails.id,
                link_text="Software Engineer",
                job_title_synonym_id=software_engineer.job_title_synonym_id,
                link_href=gen_link_href(),
                city_id=boston.id,
                country_id=boston.country_id,
                geo_subdivision_id=boston.geo_subdivision_id,
                work_environment_id=hybrid.id,
                content__html="<p>This is a job</p>",
            ),
        )
        for i in range(N)
    ]

    ## the first posting (Strava) should be the one that was opened last (most recently)
    yesterday = datetime.today() - timedelta(days=1)
    open_dates = {
        p.id: datetime(yesterday.year, yesterday.month, yesterday.day, N - ix)
        for ix, p in enumerate(postings)
    }

    for posting in postings:
        await update_posting(
            db=session,
            es=posting_search_service,
            id=posting.id,
            updates=PostingUpdate(last_opened_at=open_dates[posting.id]),
        )

    search_result = await get_posting_matches(
        db=session,
        es=posting_search_service,
        user_id=user_5.id,
        status="all",
        limit=10_000,
        offset=0,
        sort_by=PostingSortOrder.BEST_MATCH,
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
    posting_search_service: PostingSearchService,
    limit: int,
    skip: int,
) -> None:
    N = 15
    [
        await create_posting(
            db=session,
            es=posting_search_service,
            posting=PostingCreate(
                company_id=alltrails.id,
                link_text="Software Engineer",
                job_title_synonym_id=software_engineer.job_title_synonym_id,
                link_href=gen_link_href(),
                city_id=boston.id,
                country_id=boston.country_id,
                geo_subdivision_id=boston.geo_subdivision_id,
                work_environment_id=hybrid.id,
                content__html="<p>This is a job</p>",
            ),
        )
        for _ in range(N)
    ]

    postings = await get_single_company_postings(
        db=session,
        es=posting_search_service,
        user_id=None,
        slug=alltrails.slug,
        company_id=None,
        limit=limit,
        offset=skip,
    )

    assert len(postings.postings) == limit
    assert (
        await get_single_company_postings(
            db=session,
            es=posting_search_service,
            user_id=None,
            company_id=None,
            slug=strava.slug,
            limit=limit,
            offset=skip,
        )
    ).postings == []


@pytest.mark.asyncio()
async def test_get_postings_by_anon_id(
    session: AsyncSession,
    alltrails: CompanyDoNotUseOnFrontEnd,
    boston: City,
    hybrid: WorkEnvironment,
    software_engineer: JobTitle,
    posting_search_service: PostingSearchService,
) -> None:
    postings = [
        await create_posting(
            db=session,
            es=posting_search_service,
            posting=PostingCreate(
                company_id=alltrails.id,
                link_text="Software Engineer",
                job_title_synonym_id=software_engineer.job_title_synonym_id,
                link_href=gen_link_href(),
                city_id=boston.id,
                country_id=boston.country_id,
                geo_subdivision_id=boston.geo_subdivision_id,
                work_environment_id=hybrid.id,
                content__html="<p>This is a job</p>",
            ),
        )
        for _ in range(10)
    ]

    for posting in postings:
        retrieved = await get_posting_by_anonymous_id(
            db=session,
            es=posting_search_service,
            anonymous_id=posting.anonymous_id,
            user_id=None,
        )

        assert retrieved.id == posting.id

    assert (
        await get_posting_by_anonymous_id(
            db=session,
            es=posting_search_service,
            user_id=None,
            anonymous_id=uuid4(),
        )
        is None
    )


@pytest_asyncio.fixture
async def base_search(posting_search_service: PostingSearchService) -> Search:
    return Search(
        using=posting_search_service.client, index=posting_search_service.index_name
    )


async def generate_posting(
    db: AsyncSession,
    posting_search_service: PostingSearchService,
    company_id: UUID,
    link_text: str = "Software Engineer",
    job_title_synonym_id: UUID | None = None,
    link_href: str | None = None,
    city_id: UUID | None = None,
    country_id: UUID | None = None,
    geo_subdivision_id: UUID | None = None,
    work_environment_id: UUID | None = None,
    content__html: str = "<p>This is a job</p>",
    years_of_experience: int | None = None,
    salary__minimum: int | None = None,
    salary__maximum: int | None = None,
) -> Posting:
    return await create_posting(
        db=db,
        es=posting_search_service,
        posting=PostingCreate(
            company_id=company_id,
            link_text=link_text,
            job_title_synonym_id=job_title_synonym_id,
            link_href=link_href or gen_link_href(),
            city_id=city_id,
            country_id=country_id,
            geo_subdivision_id=geo_subdivision_id,
            work_environment_id=work_environment_id,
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
    posting_search_service: PostingSearchService,
    base_search: Search,
) -> None:
    yoes = [0, 2, 3, 5, 6, 10]

    postings = [
        await generate_posting(
            db=session,
            posting_search_service=posting_search_service,
            company_id=alltrails.id,
            years_of_experience=yoe,
        )
        for yoe in yoes
    ]

    postings_to_include = [p.id for p in postings if p.years_of_experience in [2, 3, 5]]

    filter = posting_search_service.build_years_of_experience_filter(
        minimum_years_of_experience=2,
        maximum_years_of_experience=5,
        show_jobs_without_years_of_experience=True,
    )

    query = base_search.query(Q("bool", must=filter)).to_dict()

    search_result = await posting_search_service.search(query=query)

    assert {p.posting_id for p in search_result.hits} == set(postings_to_include)


@pytest.mark.asyncio()
async def test_company_exlusion(
    session: AsyncSession,
    alltrails: CompanyDoNotUseOnFrontEnd,
    strava: CompanyDoNotUseOnFrontEnd,
    posting_search_service: PostingSearchService,
    base_search: Search,
) -> None:
    postings = [
        await generate_posting(
            db=session,
            posting_search_service=posting_search_service,
            company_id=company.id,
        )
        for company in [alltrails, strava]
    ]

    postings_to_include = [p.id for p in postings if p.company_id == alltrails.id]

    filter = posting_search_service.build_excluded_company_filter(
        excluded_company_ids=[strava.id]
    )

    query = base_search.query(Q("bool", must=filter)).to_dict()

    search_result = await posting_search_service.search(query=query)

    assert {p.posting_id for p in search_result.hits} == set(postings_to_include)


@pytest.mark.asyncio()
async def test_minimum_salary_including_missing(
    session: AsyncSession,
    alltrails: CompanyDoNotUseOnFrontEnd,
    posting_search_service: PostingSearchService,
    base_search: Search,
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
            posting_search_service=posting_search_service,
            company_id=alltrails.id,
            salary__minimum=minimum,
            salary__maximum=maximum,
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

    filter = posting_search_service.build_minimum_salary_filter(
        minimum_salary=95_000, show_jobs_without_salary=True
    )

    query = base_search.query(Q("bool", must=filter)).to_dict()

    search_result = await posting_search_service.search(query=query)

    assert {p.posting_id for p in search_result.hits} == set(postings_to_include)


@pytest.mark.asyncio()
async def test_minimum_salary_excluding_missing(
    session: AsyncSession,
    alltrails: CompanyDoNotUseOnFrontEnd,
    posting_search_service: PostingSearchService,
    base_search: Search,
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
            posting_search_service=posting_search_service,
            company_id=alltrails.id,
            salary__minimum=minimum,
            salary__maximum=maximum,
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
        ]
    ]

    filter = posting_search_service.build_minimum_salary_filter(
        minimum_salary=95_000, show_jobs_without_salary=False
    )

    query = base_search.query(Q("bool", must=filter)).to_dict()

    search_result = await posting_search_service.search(query=query)

    assert {p.posting_id for p in search_result.hits} == set(postings_to_include)


@pytest.mark.asyncio()
async def test_excluded_keywords(
    session: AsyncSession,
    alltrails: CompanyDoNotUseOnFrontEnd,
    posting_search_service: PostingSearchService,
    base_search: Search,
) -> None:
    postings = {
        key: await generate_posting(
            db=session,
            posting_search_service=posting_search_service,
            company_id=alltrails.id,
            content__html=f"<p>{key}</p>",
        )
        for key in ["foo", "bar", "baz", "qux"]
    }

    excluded_keywords = ["foo", "baz"]
    postings_to_include = [
        p.id for k, p in postings.items() if k not in excluded_keywords
    ]

    filter = posting_search_service.build_penalized_words_filter(
        penalize_words=excluded_keywords
    )

    query = base_search.query(Q("bool", must=filter)).to_dict()

    search_result = await posting_search_service.search(query=query)

    assert {p.posting_id for p in search_result.hits} == set(postings_to_include)


@pytest.mark.asyncio()
async def test_exclusively_show(
    session: AsyncSession,
    alltrails: CompanyDoNotUseOnFrontEnd,
    strava: CompanyDoNotUseOnFrontEnd,
    posting_search_service: PostingSearchService,
) -> None:
    user = await create_user(
        db=session,
        first_name="example",
        email="example",
        email_frequency_days=7,
        propelauth_user_id=str(uuid4()),
    )

    await update_user(
        db=session,
        id=user.id,
        updates=UserUpdate(preferences__exclusively_match__keywords=True),
    )

    postings = {
        key: await generate_posting(
            db=session,
            posting_search_service=posting_search_service,
            company_id=alltrails.id,
            content__html=f"<p>{key}</p>",
        )
        for key in ["foo", "bar", "baz", "qux"]
    }

    favorite_keywords = ["foo", "baz"]
    postings_to_include = [p.id for k, p in postings.items() if k in favorite_keywords]

    for keyword in favorite_keywords:
        await create_keyword_preference(
            db=session,
            user_id=user.id,
            keyword=keyword,
            status=PreferenceFavoriteIgnoreEnum.FAVORITED,
        )

    search_result = await get_posting_matches(
        db=session,
        es=posting_search_service,
        user_id=user.id,
        status="all",
        limit=8,
        offset=0,
        sort_by=PostingSortOrder.BEST_MATCH,
    )

    assert {p.id for p in search_result.postings} == set(postings_to_include)

    await update_user(
        db=session,
        id=user.id,
        updates=UserUpdate(
            preferences__exclusively_match__keywords=False,
            preferences__exclusively_match__favorite_companies=True,
        ),
    )

    await create_company_preference(
        db=session,
        company_id=alltrails.id,
        status=PreferenceFavoriteIgnoreEnum.FAVORITED,
        user_id=user.id,
    )

    strava_postings = {
        key: await generate_posting(
            db=session,
            posting_search_service=posting_search_service,
            company_id=strava.id,
            content__html=f"<p>{key}</p>",
        )
        for key in ["foo", "bar", "baz", "qux"]
    }

    search_result = await get_posting_matches(
        db=session,
        es=posting_search_service,
        user_id=user.id,
        status="all",
        limit=8,
        offset=0,
        sort_by=PostingSortOrder.BEST_MATCH,
    )

    assert len(search_result.postings) > 0
    assert [
        p.id not in [s.id for s in strava_postings.values()]
        for p in search_result.postings
    ]

    await update_user(
        db=session,
        id=user.id,
        updates=UserUpdate(
            preferences__exclusively_match__favorite_companies=False,
            preferences__exclusively_match__industry=True,
        ),
    )

    tech = await create_company_industry(
        db=session,
        industry_name="Tech",
    )
    finance = await create_company_industry(
        db=session,
        industry_name="Finance",
    )

    await update_company(
        db=session,
        company_id=alltrails.id,
        updates=CompanyUpdate(company_industry_id=finance.id),
    )

    await update_company(
        db=session,
        company_id=strava.id,
        updates=CompanyUpdate(company_industry_id=tech.id),
    )

    await create_company_industry_preference(
        db=session,
        user_id=user.id,
        company_industry_id=tech.id,
        status=PreferenceFavoriteIgnoreEnum.FAVORITED,
    )

    strava_postings = {
        key: await generate_posting(
            db=session,
            posting_search_service=posting_search_service,
            company_id=strava.id,
            content__html=f"<p>{key}</p>",
        )
        for key in ["foo", "bar", "baz", "qux"]
    }

    search_result = await get_posting_matches(
        db=session,
        es=posting_search_service,
        user_id=user.id,
        status="all",
        limit=8,
        offset=0,
        sort_by=PostingSortOrder.BEST_MATCH,
    )

    assert len(search_result.postings) > 0
    assert [
        p.id in [s.id for s in strava_postings.values()] for p in search_result.postings
    ]
    assert [
        p.id not in [s.id for s in postings.values()] for p in search_result.postings
    ]


@pytest.mark.parametrize("pref", ["foo", "Foo"])
@pytest.mark.asyncio()
async def test_keyword_case_insensitive(
    session: AsyncSession,
    alltrails: CompanyDoNotUseOnFrontEnd,
    posting_search_service: PostingSearchService,
    pref: str,
) -> None:
    user = await create_user(
        db=session,
        first_name="example",
        email="example",
        email_frequency_days=7,
        propelauth_user_id=str(uuid4()),
    )

    await update_user(
        db=session,
        id=user.id,
        updates=UserUpdate(preferences__exclusively_match__keywords=True),
    )

    postings = {
        key: await generate_posting(
            db=session,
            posting_search_service=posting_search_service,
            company_id=alltrails.id,
            content__html=f"<p>{key}</p>",
        )
        for key in ["Foo", "bar", "foo Bar", "foo"]
    }

    expected_postings = {postings["Foo"].id, postings["foo Bar"].id, postings["foo"].id}
    favorite_keywords = [pref]

    for keyword in favorite_keywords:
        await create_keyword_preference(
            db=session,
            user_id=user.id,
            keyword=keyword,
            status=PreferenceFavoriteIgnoreEnum.FAVORITED,
        )

    search_result = await get_posting_matches(
        db=session,
        es=posting_search_service,
        user_id=user.id,
        status="all",
        limit=8,
        offset=0,
        sort_by=PostingSortOrder.BEST_MATCH,
    )

    assert {s.id for s in search_result.postings} == expected_postings


@pytest.mark.asyncio()
async def test_posting_ordering_matches__order_by_favorite_company_within_week(
    session: AsyncSession,
    alltrails: CompanyDoNotUseOnFrontEnd,
    strava: CompanyDoNotUseOnFrontEnd,
    software_engineer: JobTitle,
    posting_search_service: PostingSearchService,
) -> None:
    user = await create_user(
        db=session,
        first_name="example",
        email="example",
        email_frequency_days=7,
        propelauth_user_id=str(uuid4()),
    )

    for weeks_since_last_opened in range(10):
        p_alltrails = await generate_posting(
            db=session,
            posting_search_service=posting_search_service,
            company_id=strava.id,
        )
        p_strava = await generate_posting(
            db=session,
            posting_search_service=posting_search_service,
            company_id=alltrails.id,
        )

        await update_posting(
            db=session,
            es=posting_search_service,
            id=p_strava.id,
            updates=PostingUpdate(
                last_opened_at=(
                    datetime.now(tz=timezone.utc)
                    - timedelta(weeks=weeks_since_last_opened // 2)
                )
            ),
        )
        await update_posting(
            db=session,
            es=posting_search_service,
            id=p_alltrails.id,
            updates=PostingUpdate(
                last_opened_at=(
                    datetime.now(tz=timezone.utc)
                    - timedelta(weeks=weeks_since_last_opened // 2)
                )
            ),
        )

    await create_company_preference(
        db=session,
        company_id=alltrails.id,
        status=PreferenceFavoriteIgnoreEnum.FAVORITED,
        user_id=user.id,
    )

    await create_job_title_preference(
        db=session,
        user_id=user.id,
        job_title_id=software_engineer.job_title_id,
    )

    postings = await get_posting_matches(
        db=session,
        es=posting_search_service,
        user_id=user.id,
        status="all",
        limit=10_000,
        offset=0,
        sort_by=PostingSortOrder.BEST_MATCH,
    )

    week_options = {
        (datetime.now(tz=timezone.utc) - posting.last_opened_at).days
        for posting in postings.postings
    }

    for weeks in week_options:
        postings_for_week = [
            posting
            for posting in postings.postings
            if (datetime.now(tz=timezone.utc) - posting.last_opened_at).days == weeks
        ]

        """AllTrails should always appear before Strava within the same week, since it's a favorite company"""
        has_seen_strava = False
        for posting in postings_for_week:
            if posting.company.name == alltrails.name:
                assert not has_seen_strava

            if posting.company.name == strava.name:
                has_seen_strava = True
