import pytest

from artemis.types.internal.crud.companies import CompanyCreate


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
    with pytest.raises(
        ValueError, match="ATS name must be one of the available ATS systems"
    ):
        CompanyCreate(
            name="Foo Bar",
            ats_api_url="https://boards-api.greenhouse.io/v1/boards/foo/jobs",
            site_url="https://example.com",
            ats_name="Foo Bar",
            board_url="https://boards.greenhouse.io/foo",
            description="foobar",
            staging_area_id=4,
        )

    company = CompanyCreate(
        name="Foo Bar",
        ats_api_url="https://boards-api.greenhouse.io/v1/boards/foo/jobs",
        site_url=site_url,
        ats_name="Greenhouse",
        board_url="https://boards.greenhouse.io/foo",
        description="foobar",
        staging_area_id=5,
    )

    assert company.name == "Foo Bar"
    assert company.ats_api_url == "https://boards-api.greenhouse.io/v1/boards/foo/jobs"
    assert company.site_url == "https://example.com"
    assert company.ats_name == "Greenhouse"


@pytest.mark.asyncio()
async def test_company_create_ats_url_validation() -> None:
    with pytest.raises(
        ValueError,
        match="ATS API URL must match one of the `api_url_constructor` patterns in the ATSes defined",
    ):
        CompanyCreate(
            name="Foo Bar",
            site_url="https://example.com",
            ats_name="Greenhouse",
            ats_api_url="https://example.com",
            board_url="https://boards.greenhouse.io/foo",
            description="foobar",
            staging_area_id=6,
        )

    assert (
        CompanyCreate(
            name="Foo Bar",
            site_url="https://example.com",
            ats_name="Greenhouse",
            ats_api_url="https://boards-api.greenhouse.io/v1/boards/strava/jobs",
            board_url="https://boards.greenhouse.io/foo",
            description="foobar",
            staging_area_id=7,
        ).name
        == "Foo Bar"
    )
