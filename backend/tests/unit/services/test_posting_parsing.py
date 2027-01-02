from unittest.mock import AsyncMock, patch

import pytest
from anthropic.types.parsed_message import ParsedMessage, ParsedTextBlock
from anthropic.types import Usage

from artemis.db.models import JobTitle, JobTitleSynonym
from artemis.services.posting_parsing import core
from artemis.types.internal.posting_parsing import (
    EmploymentType,
    JobPosting,
    Salary,
    WorkEnvironment,
    YearsOfExperience,
)


@pytest.fixture
def job_title_options() -> list[JobTitleSynonym]:
    return [
        JobTitleSynonym(id=1, name="Software Engineer"),
        JobTitleSynonym(id=2, name="Data Scientist"),
        JobTitleSynonym(id=3, name="Designer"),
    ]


@pytest.mark.parametrize(
    "job_title,expectation",
    [
        ("software engineer", 1),
        ("data scientist", 2),
        ("designer", 3),
        ("UX designer", 3),
        ("senior UX designer", 3),
        ("senior UI/UX designer", 3),
        ("senior software engineer", 1),
        ("(software) engineer", 1),
        ("foobar", None),
    ],
)
@pytest.mark.asyncio()
async def test_parse_job_title(
    job_title,
    expectation,
    job_title_options: list[JobTitle],
) -> None:
    assert (
        core.parse_job_title(
            job_title,
            job_title_options,
        )
        == expectation
    )


@pytest.mark.parametrize(
    "stop_reason, job_board_salary, claude_salary, expected_salary",
    [
        ("end_turn", (None, None), (150_000, 190_000), (150_000, 190_000)),
        ("end_turn", (100_000, 120_000), (150_000, 190_000), (100_000, 120_000)),
        ("end_turn", (100_000, None), (150_000, 190_000), (150_000, 190_000)),
        ("end_turn", (None, None), (45, 60), (None, None)),
        ("refusal", (None, None), (150_000, 190_000), None),
    ],
)
@pytest.mark.asyncio()
async def test_extract_posting_metadata(
    stop_reason, job_board_salary, claude_salary, expected_salary
) -> None:
    response = ParsedMessage(
        id="foo",
        content=[
            ParsedTextBlock[core.PostingMetadata](
                type="text",
                text="",
                parsed_output=core.PostingMetadata(
                    salary_minimum=claude_salary[0],
                    salary_maximum=claude_salary[1],
                    years_of_experience=5,
                    work_environment="remote",
                    employment_type="fulltime",
                ),
            )
        ],
        model="claude-haiku-5-5",
        role="assistant",
        stop_reason=stop_reason,
        type="message",
        usage=Usage(input_tokens=1, output_tokens=1),
    )

    with patch(
        "artemis.services.posting_parsing.core.claude_client.messages.parse",
        new_callable=AsyncMock,
        return_value=response,
    ):
        metadata = await core.extract_posting_metadata(
            JobPosting(
                text="Software Engineer",
                href="foo",
                work_environment=WorkEnvironment(),
                employment_type=EmploymentType(),
                salary=Salary(minimum=job_board_salary[0], maximum=job_board_salary[1]),
                years_of_experience=YearsOfExperience(),
            )
        )

    assert (
        metadata and (metadata.salary_minimum, metadata.salary_maximum)
    ) == expected_salary
