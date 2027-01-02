from unittest import mock

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.crud.companies import update_company
from artemis.db.models import ATS, Company
from artemis.services.job_board_repair import repair_job_board
from artemis.types.internal.crud.companies import CompanyUpdate
from tests.jobs.test_posting_collection import SessionManagerMock

BROKEN_API_URL = "https://boards-api.greenhouse.io/v1/boards/strava/jobs"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "careers_page, expected_api_url",
    [
        (
            '<a href="https://jobs.ashbyhq.com/Renamed/1">A</a>'
            '<a href="https://jobs.ashbyhq.com/renamed/2">B</a>',
            "https://api.ashbyhq.com/posting-api/job-board/renamed",
        ),
        (
            '<a href="https://jobs.ashbyhq.com/renamed">Us</a>'
            '<a href="https://jobs.lever.co/partner">Partner</a>',
            None,
        ),
        ('<a href="https://boards.greenhouse.io/AllTrails">Jobs</a>', None),
    ],
    ids=["one board", "several boards", "board of another company"],
)
async def test_job_board_is_only_replaced_by_an_unambiguous_match(
    strava: Company,
    alltrails: Company,
    session: AsyncSession,
    careers_page: str,
    expected_api_url: str | None,
):
    await update_company(
        session, company_id=strava.id, updates=CompanyUpdate(ats_is_incorrect=True)
    )

    with mock.patch(
        "artemis.services.job_board_repair.SessionManager",
        side_effect=lambda: SessionManagerMock(session),
    ), mock.patch(
        "artemis.services.job_board_repair.fetch_page",
        return_value=("https://strava.com/careers", careers_page),
    ), mock.patch(
        "artemis.services.job_board_repair.has_jobs", return_value=True
    ):
        await repair_job_board(strava.id, strava.site_url, BROKEN_API_URL)

    company = (
        await session.execute(
            select(
                Company.ats_name, Company.ats_api_url, Company.ats_is_incorrect
            ).where(Company.id == strava.id)
        )
    ).one()

    assert tuple(company) == (
        (ATS.ASHBY, expected_api_url, False)
        if expected_api_url
        else (ATS.GREENHOUSE, BROKEN_API_URL, True)
    )
