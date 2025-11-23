import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.crud.companies import create_company
from artemis.db.models import ATS
from artemis.types.client.response import Company
from artemis.types.internal.crud.companies import CompanyCreate


@pytest.mark.asyncio()
async def test_getting_companies_returns_correct_keys(
    client: AsyncClient, session: AsyncSession
):
    names = ["Baltimore Orioles", "CollegeVine", "Klaviyo"]
    added = []

    for name in names:
        c = await create_company(
            db=session,
            company=CompanyCreate(
                name=name,
                ats_api_url=f"https://boards-api.greenhouse.io/v1/boards/{name}/jobs",
                site_url=f"https://example-{name}.com",
                ats_name=ATS.GREENHOUSE,
                board_url="https://boards.greenhouse.io/foo" + name,
                description="foobar",
                staging_area_id=3,
            ),
        )
        added.append(c)

    response = await client.get("/api/companies")
    companies = response.json()

    for company in companies:
        assert sorted(company.keys()) == sorted(Company.model_fields.keys())

    assert [c["name"] for c in companies] == names
    assert [c["id"] for c in companies] == [str(c.id) for c in added]
