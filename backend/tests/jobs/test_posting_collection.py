import json
from datetime import datetime
from unittest import mock
from uuid import UUID
from warnings import warn

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.common.core import create_md5_hash
from artemis.crud.cities import create_country as _create_country
from artemis.crud.cities import create_geo_subdivision as _create_geo_subdivision
from artemis.crud.companies import update_company
from artemis.crud.postings import create_posting, get_postings_single_company
from artemis.db.models import City, Company
from artemis.etl.posting_collection import extract_postings_from_ats
from artemis.services.posting_search import PostingSearchService
from artemis.types.internal.crud.companies import CompanyUpdate
from artemis.types.internal.crud.postings import PostingCreate
from artemis.types.internal.posting_parsing import (
    EmploymentType,
    JobPosting,
    Salary,
    WorkEnvironment,
    YearsOfExperience,
)
from artemis.worker.main import ingest_postings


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
    posting_search_service: PostingSearchService,
):
    for title in [
        "should-be-deleted",
        "should-be-updated",
        "no-changes",
        "should-be-reopened",
    ]:
        await create_posting(
            db=session,
            es=posting_search_service,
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
    posting_search_service: PostingSearchService,
):
    with mock.patch(
        "zen.hatchet.main.SessionManager",
        side_effect=lambda: SessionManagerMock(session),
    ), mock.patch(
        "zen.services.s3.S3Service.get_object",
        new_callable=mock.AsyncMock,
        return_value=json.dumps(
            [
                JobPosting(
                    text=title if title != "should-be-updated" else "new-title",
                    href=gen_link_href(title),
                    city="Boston, MA",
                    country="USA",
                    work_environment=WorkEnvironment(),
                    years_of_experience=YearsOfExperience(),
                    salary=Salary(),
                    employment_type=EmploymentType(),
                ).model_dump()
                for title in [
                    "should-be-updated",
                    "no-changes",
                    "new-posting-1",
                    "new-posting-2",
                    "should-be-reopened",
                ]
            ]
        ),
    ) as mock_collect_postings, mock.patch(
        "zen.services.posting_parsing.core.extract_metadata_using_openai",
        return_value={},
    ), mock.patch(
        "zen.hatchet.main.PostingSearchService",
        return_value=posting_search_service,
    ):
        await ingest_postings(company_id=strava.id, s3_key="", result_hash="new-hash")

        mock_collect_postings.assert_called_once()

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
    posting_search_service: PostingSearchService,
):
    initial_postings = await get_postings_single_company(
        db=session, company_id=strava.id, only_open=False
    )
    with mock.patch(
        "zen.hatchet.main.SessionManager",
        side_effect=lambda: SessionManagerMock(session),
    ), mock.patch(
        "zen.hatchet.main.PostingSearchService",
        return_value=posting_search_service,
    ), mock.patch(
        "zen.services.s3.S3Service.get_object",
        new_callable=mock.AsyncMock,
        return_value=json.dumps(
            [
                JobPosting(
                    text="new-title",
                    href=gen_link_href("should-be-updated"),
                    city=nyc.name,
                    country="USA",
                    work_environment=WorkEnvironment(),
                    years_of_experience=YearsOfExperience(),
                    salary=Salary(),
                    employment_type=EmploymentType(),
                ).model_dump(),
                JobPosting(
                    text="no-changes",
                    href=gen_link_href("no-changes"),
                    work_environment=WorkEnvironment(),
                    years_of_experience=YearsOfExperience(),
                    salary=Salary(),
                    employment_type=EmploymentType(),
                ).model_dump(),
            ]
        ),
    ) as mock_s3_get_object:
        await ingest_postings(company_id=strava.id, s3_key="", result_hash="new-hash")
        mock_s3_get_object.assert_called_once()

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
            assert assert_timestamps_equal_ish(posting.updated_at, initial.updated_at)
        elif posting.link_text == "new-title":
            assert posting.is_open is True
            assert assert_timestamps_not_equal_ish(
                posting.updated_at, initial.updated_at
            )
        elif posting.link_text == "should-be-deleted":
            assert posting.is_open is False
            assert posting.city_id == initial.city_id
            assert assert_timestamps_not_equal_ish(
                posting.updated_at, initial.updated_at
            )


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
        "zen.services.ats.ATS.collect_postings",
        return_value=job_postings,
    ) as mock_collector, mock.patch(
        "zen.services.s3.S3Service.put_object",
        new_callable=mock.AsyncMock,
    ) as mock_s3_putter, mock.patch(
        "zen.common.core.create_md5_hash", return_value=expected_hash
    ):
        assert (
            await extract_postings_from_ats(company=strava)
        ).result_hash == expected_hash
        mock_collector.assert_called_once()
        mock_s3_putter.assert_called_once()

    new = await update_company(
        db=session,
        company_id=strava.id,
        updates=CompanyUpdate(last_ats_extraction_response_content_hash=expected_hash),
    )

    with mock.patch(
        "zen.services.ats.ATS.collect_postings",
        return_value=job_postings,
    ) as mock_collector, mock.patch(
        "zen.services.s3.S3Service.put_object",
        new_callable=mock.AsyncMock,
    ) as mock_s3_putter, mock.patch(
        "zen.common.core.create_md5_hash", return_value=expected_hash
    ):
        assert (await extract_postings_from_ats(company=new)) is None
        mock_collector.assert_called_once()
        mock_s3_putter.assert_not_called()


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
