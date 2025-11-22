import pytest

from artemis.types.internal.crud.companies import CompanyCreate
from artemis.db.models import ATS


@pytest.mark.parametrize(
    "site_url",
    [
        "https://www.example.com",
        "https://example.com?foo=bar",
        "https://example.com/",
    ],
)
@pytest.mark.asyncio()
async def test_company_create_validation(site_url: str) -> None:
    company = CompanyCreate(
        name="Foo Bar",
        ats_api_url="https://boards-api.greenhouse.io/v1/boards/foo/jobs",
        site_url=site_url,
        ats_name=ATS.GREENHOUSE,
        board_url="https://boards.greenhouse.io/foo",
        description="foobar",
        staging_area_id=5,
    )

    assert company.name == "Foo Bar"
    assert company.ats_api_url == "https://boards-api.greenhouse.io/v1/boards/foo/jobs"
    assert company.site_url == "https://example.com"
    assert company.ats_name == ATS.GREENHOUSE


@pytest.mark.asyncio()
async def test_company_create_ats_url_validation() -> None:
    with pytest.raises(
        ValueError,
        match="ATS API URL must match one of the `api_url_constructor` patterns in the ATSes defined",
    ):
        CompanyCreate(
            name="Foo Bar",
            site_url="https://example.com",
            ats_name=ATS.GREENHOUSE,
            ats_api_url="https://example.com",
            board_url="https://boards.greenhouse.io/foo",
            description="foobar",
            staging_area_id=6,
        )

    assert (
        CompanyCreate(
            name="Foo Bar",
            site_url="https://example.com",
            ats_name=ATS.GREENHOUSE,
            ats_api_url="https://boards-api.greenhouse.io/v1/boards/strava/jobs",
            board_url="https://boards.greenhouse.io/foo",
            description="foobar",
            staging_area_id=7,
        ).name
        == "Foo Bar"
    )
