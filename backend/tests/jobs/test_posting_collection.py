import json
from datetime import datetime
from unittest import mock
from uuid import UUID
from warnings import warn

import pytest
import pytest_asyncio
from anthropic import AnthropicError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.common.core import create_md5_hash
from artemis.crud.applications import create_application
from artemis.crud.cities import create_country as _create_country
from artemis.crud.cities import create_geo_subdivision as _create_geo_subdivision
from artemis.crud.companies import get_company_for_backend_use_only
from artemis.crud.postings import create_posting, get_postings_single_company
from artemis.crud.users import create_user
from artemis.db.models import Application, ApplicationStatus, City, Company
from artemis.etl.posting_collection import extract_postings_from_ats
from artemis.services.posting_parsing.core import PostingMetadata
from artemis.types.internal.crud.auth import UserRegistration
from artemis.types.internal.crud.postings import PostingCreate
from artemis.types.internal.posting_parsing import (
    EmploymentType,
    JobPosting,
    Salary,
    WorkEnvironment,
    YearsOfExperience,
)
from artemis.worker.main import PostingParsingError, ingest_postings

HYBRID_FULLTIME_METADATA = PostingMetadata(
    salary_minimum=None,
    salary_maximum=None,
    years_of_experience=None,
    work_environment="hybrid",
    employment_type="fulltime",
)


async def create_country(
    session: AsyncSession,
    name: str = "United States",
    iso2: str = "US",
    iso3: str = "USA",
):
    return await _create_country(db=session, name=name, iso2=iso2, iso3=iso3)


async def create_geo_subdivision(session: AsyncSession, name: str, country_id: UUID):
    return await _create_geo_subdivision(db=session, name=name, country_id=country_id)


def gen_link_href(title: str) -> str:
    return f"https://boards.greenhouse.io/strava/{title}"


def extract_title_from_href(href: str) -> str:
    return href.split("/")[-1]


@pytest_asyncio.fixture()
async def seed(
    strava: Company,
    boston: City,
    session: AsyncSession,
    fulltime,
    hybrid,
    software_engineer,
):
    for title in [
        "should-be-deleted",
        "should-be-updated",
        "no-changes",
        "should-be-reopened",
    ]:
        await create_posting(
            db=session,
            posting=PostingCreate(
                company_id=strava.id,
                link_text=title,
                link_href=gen_link_href(title),
                city__freetext="Boston, MA",
                country__freetext="USA",
                city_id=boston.id,
                country_id=boston.country_id,
                geo_subdivision_id=boston.geo_subdivision_id,
                is_open=title != "should-be-reopened",
                work_environment_id=hybrid.id,
                employment_type_id=fulltime.id,
                job_title_synonym_id=software_engineer.job_title_synonym_id,
            ),
        )


def assert_timestamps_equal_ish(ts1: datetime, ts2: datetime) -> bool:
    return (ts1 - ts2).total_seconds() < 0.05


def assert_timestamps_not_equal_ish(ts1: datetime, ts2: datetime) -> bool:
    return (ts1 - ts2).total_seconds() > 0.05


@pytest.mark.asyncio()
async def test_collecting_postings(
    seed,
    strava: Company,
    boston: City,
    session: AsyncSession,
):
    with mock.patch(
        "artemis.worker.main.SessionManager",
        side_effect=lambda: SessionManagerMock(session),
    ), mock.patch(
        "artemis.etl.posting_collection.extract_posting_metadata",
        return_value=HYBRID_FULLTIME_METADATA,
    ):
        await ingest_postings(
            company_id=strava.id,
            result_hash="new-hash",
            parsed_postings=[
                JobPosting(
                    text=title if title != "should-be-updated" else "new-title",
                    href=gen_link_href(title),
                    city="Boston, MA",
                    country="USA",
                    work_environment=WorkEnvironment(),
                    years_of_experience=YearsOfExperience(),
                    salary=Salary(),
                    employment_type=EmploymentType(),
                )
                for title in [
                    "should-be-updated",
                    "no-changes",
                    "new-posting-1",
                    "new-posting-2",
                    "should-be-reopened",
                ]
            ],
        )

    for posting in await get_postings_single_company(
        db=session, company_id=strava.id, only_open=False
    ):
        href = extract_title_from_href(posting.link_href)
        match href:
            case "should-be-deleted":
                assert posting.is_open is False
                assert posting.link_text == "should-be-deleted"
                assert posting.city_id == boston.id
                assert posting.company_id == strava.id
                assert posting.updated_at != posting.created_at
            case "should-be-updated":
                assert posting.link_text == "new-title"
                assert posting.is_open
                assert posting.city_id == boston.id
                assert posting.company_id == strava.id
                assert posting.updated_at != posting.created_at
            case "no-changes":
                assert posting.link_text == "no-changes"
                assert posting.is_open
                assert posting.city_id == boston.id
                assert posting.company_id == strava.id
                assert assert_timestamps_equal_ish(
                    posting.updated_at, posting.created_at
                )
            case "new-posting-1":
                assert posting.link_text == "new-posting-1"
                assert posting.is_open
                assert posting.city_id == boston.id
                assert posting.company_id == strava.id
                assert assert_timestamps_equal_ish(
                    posting.updated_at, posting.created_at
                )
                assert assert_timestamps_equal_ish(
                    posting.last_opened_at, posting.created_at
                )
            case "new-posting-2":
                assert posting.link_text == "new-posting-2"
                assert posting.is_open
                assert posting.city_id == boston.id
                assert posting.company_id == strava.id
                assert assert_timestamps_equal_ish(
                    posting.updated_at, posting.created_at
                )
                assert assert_timestamps_equal_ish(
                    posting.last_opened_at, posting.created_at
                )
            case "should-be-reopened":
                assert posting.link_text == "should-be-reopened"
                assert posting.is_open
                assert posting.city_id == boston.id
                assert posting.company_id == strava.id
                assert assert_timestamps_not_equal_ish(
                    posting.updated_at, posting.created_at
                )
                assert assert_timestamps_not_equal_ish(
                    posting.last_opened_at, posting.created_at
                )
            case _:
                raise Exception("You missed a case")


@pytest.mark.asyncio()
async def test_posting_updated_correctly(
    seed,
    strava: Company,
    nyc: City,
    session: AsyncSession,
):
    initial_postings = await get_postings_single_company(
        db=session, company_id=strava.id, only_open=False
    )
    with mock.patch(
        "artemis.worker.main.SessionManager",
        side_effect=lambda: SessionManagerMock(session),
    ):
        await ingest_postings(
            company_id=strava.id,
            parsed_postings=[
                JobPosting(
                    text="new-title",
                    href=gen_link_href("should-be-updated"),
                    city=nyc.name,
                    country="USA",
                    work_environment=WorkEnvironment(),
                    years_of_experience=YearsOfExperience(),
                    salary=Salary(),
                    employment_type=EmploymentType(),
                ),
                JobPosting(
                    text="no-changes",
                    href=gen_link_href("no-changes"),
                    work_environment=WorkEnvironment(),
                    years_of_experience=YearsOfExperience(),
                    salary=Salary(),
                    employment_type=EmploymentType(),
                ),
            ],
            result_hash="new-hash",
        )

    postings = await get_postings_single_company(
        db=session, company_id=strava.id, only_open=False
    )

    for posting in postings:
        initial = next(
            filter(lambda p: p.link_href == posting.link_href, initial_postings), None
        )
        if posting.link_text == "no-changes":
            assert posting.is_open == initial.is_open
            assert posting.city_id == initial.city_id
        elif posting.link_text == "new-title":
            assert posting.is_open is True
        elif posting.link_text == "should-be-deleted":
            assert posting.is_open is False
            assert posting.city_id == initial.city_id


@pytest.mark.asyncio()
async def test_hash_correctly_skips_if_no_change(
    seed, strava: Company, session: AsyncSession
):
    job_postings = [
        JobPosting(
            text="new-title",
            href=gen_link_href("should-be-updated"),
            city="New York, NY",
            country="USA",
            work_environment=WorkEnvironment(),
            years_of_experience=YearsOfExperience(),
            salary=Salary(),
            employment_type=EmploymentType(),
        ),
        JobPosting(
            text="no-changes",
            href=gen_link_href("no-changes"),
            work_environment=WorkEnvironment(),
            years_of_experience=YearsOfExperience(),
            salary=Salary(),
            employment_type=EmploymentType(),
        ),
    ]

    json_blob = json.dumps([j.model_dump() for j in job_postings])
    expected_hash = create_md5_hash(json_blob)

    with mock.patch(
        "artemis.services.ats.ATS.collect_postings",
        return_value=job_postings,
    ) as mock_collector, mock.patch(
        "artemis.common.core.create_md5_hash", return_value=expected_hash
    ):
        assert (
            await extract_postings_from_ats(company=strava)
        ).result_hash == expected_hash
        mock_collector.assert_called_once()


@pytest.mark.asyncio()
async def test_llm_failure_only_skips_the_failing_posting(
    seed,
    strava: Company,
    session: AsyncSession,
):
    failing_href = gen_link_href("llm-fails")
    working_href = gen_link_href("llm-works")

    async def fail_for_one_posting(posting: JobPosting) -> PostingMetadata:
        if posting.href == failing_href:
            raise AnthropicError("No credits remaining")

        return HYBRID_FULLTIME_METADATA

    with mock.patch(
        "artemis.worker.main.SessionManager",
        side_effect=lambda: SessionManagerMock(session),
    ), mock.patch(
        "artemis.etl.posting_collection.extract_posting_metadata",
        side_effect=fail_for_one_posting,
    ):
        with pytest.raises(PostingParsingError):
            await ingest_postings(
                company_id=strava.id,
                result_hash="new-hash",
                parsed_postings=[
                    JobPosting(
                        text="Software Engineer",
                        href=href,
                        city="Boston, MA",
                        country="USA",
                        work_environment=WorkEnvironment(),
                        years_of_experience=YearsOfExperience(),
                        salary=Salary(),
                        employment_type=EmploymentType(),
                    )
                    for href in [failing_href, working_href]
                ],
            )

    is_open_by_href = {
        posting.link_href: posting.is_open
        for posting in await get_postings_single_company(
            db=session, company_id=strava.id, only_open=False
        )
    }

    assert failing_href not in is_open_by_href
    assert is_open_by_href[working_href]
    assert not is_open_by_href[gen_link_href("should-be-deleted")]

    ## The hash has to stay unset so that the next run retries the failed posting
    company = await session.scalar(
        select(Company)
        .where(Company.id == strava.id)
        .execution_options(populate_existing=True)
    )
    assert company.last_ats_extraction_response_content_hash != "new-hash"


class SessionManagerMock:
    def __init__(self, session: AsyncSession):
        self.mock_session = session

    async def __aenter__(self):
        return self.mock_session

    async def __aexit__(self, exc_type, exc_value, traceback):
        if exc_type is not None:
            warn("Transaction failed. Rolling back.")
            await self.mock_session.rollback()
        await self.mock_session.close()


@pytest.mark.asyncio()
async def test_postings_with_applications_close_when_job_board_is_empty(
    seed,
    strava: Company,
    session: AsyncSession,
):
    user = await create_user(
        session,
        UserRegistration(first_name="Anna", email="anna@example.com", password="x"),
    )
    applied_posting = (
        await get_postings_single_company(
            db=session, company_id=strava.id, only_open=True
        )
    )[0]
    await create_application(
        session, user.id, applied_posting, ApplicationStatus.APPLIED
    )

    with mock.patch(
        "artemis.worker.main.SessionManager",
        side_effect=lambda: SessionManagerMock(session),
    ), mock.patch("artemis.services.ats.ATS.perform_fetch", return_value={"jobs": []}):
        result = await extract_postings_from_ats(
            company=await get_company_for_backend_use_only(session, strava.id)
        )
        assert result is not None
        await ingest_postings(strava.id, result.postings, result.result_hash)

    assert not await get_postings_single_company(
        db=session, company_id=strava.id, only_open=True
    )
    assert (
        await session.execute(
            select(Application.posting_id, Application.posting_is_open)
        )
    ).all() == [(applied_posting.id, False)]
