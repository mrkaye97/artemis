from json import dumps
from typing import Optional
from unittest.mock import AsyncMock, patch

import openai
import pytest
from nltk import sent_tokenize  # type: ignore

import artemis.types.internal.posting_parsing as schemas
from artemis.db.models import EmploymentType, JobTitle, JobTitleSynonym, WorkEnvironment
from artemis.services.posting_parsing import core
from artemis.services.posting_parsing.employment_type import parse_employment_type
from artemis.services.posting_parsing.salary import parse_salary
from artemis.services.posting_parsing.work_environment import parse_work_environment
from artemis.services.posting_parsing.years_of_experience import (
    parse_years_of_experience,
)


class MockResponse:
    def __init__(self, text, status, json) -> None:
        self._text = text
        self.status = status
        self._json = json

    async def text(self) -> str:
        return self._text

    async def json(self) -> str:
        return self._json

    async def __aexit__(self, exc_type, exc, tb) -> None:
        pass

    async def __aenter__(self) -> None:
        return self


@pytest.fixture()
def job_title() -> str:
    return "Software Engineer"


@pytest.fixture
def work_environment_options() -> list[WorkEnvironment]:
    return [
        WorkEnvironment(id=1, name="remote"),
        WorkEnvironment(id=2, name="hybrid"),
        WorkEnvironment(id=3, name="onsite"),
    ]


@pytest.fixture
def job_title_options() -> list[JobTitleSynonym]:
    return [
        JobTitleSynonym(id=1, name="Software Engineer"),
        JobTitleSynonym(id=2, name="Data Scientist"),
        JobTitleSynonym(id=3, name="Designer"),
    ]


@pytest.fixture
def employment_type_options() -> list[EmploymentType]:
    return [
        EmploymentType(id=1, name="Full time"),
        EmploymentType(id=2, name="Internship"),
        EmploymentType(id=3, name="Contract"),
    ]


@pytest.fixture
def posting_html_content() -> str:
    return "<p>This is a remote job.</p>"


@pytest.mark.parametrize(
    "employment_type,expectation",
    [
        ("fulltime", 1),
        ("full-time", 1),
        ("full time", 1),
        ("Full time", 1),
        ("intern", 2),
        ("internship", 2),
        ("contract", 3),
    ],
)
@pytest.mark.asyncio()
async def test_parse_employment_type__canonical(
    employment_type,
    expectation,
    job_title,
    employment_type_options: list[EmploymentType],
    posting_html_content: str,
) -> None:
    assert (
        await parse_employment_type(
            posting_html_content=posting_html_content,
            employment_type=schemas.EmploymentType(employment_type=employment_type),
            employment_type_options=employment_type_options,
            title=job_title,
        )
        == expectation
    )


@pytest.mark.asyncio()
async def test_parse_employment_type__no_exact_match_initially(
    job_title: str,
    employment_type_options: list[EmploymentType],
    posting_html_content: str,
) -> None:
    employment_type = schemas.EmploymentType(employment_type="This is an internship.")

    result = await parse_employment_type(
        posting_html_content, employment_type, job_title, employment_type_options
    )

    assert result == 2


@pytest.mark.parametrize(
    "qualifications,expectation",
    [
        ("<p>5+ years of experience</p>", 5),
        ("<p>Five years of experience</p>", 5),
        ("<p>5 years of experience in Foo. 10+ years of experience in bar</p>", 10),
        (
            "<p>This is some content. This job's years of experience requirement is 3-5 years of React and 7+ years as a frontend developer</p>",
            7,
        ),
        (
            "<p>This is some content. 3-5 years of React experience and 7+ years as a frontend developer</p>",
            7,
        ),
        (
            "<p>This is some content. 3 - 5+ years of React experience and 7+ years as a frontend developer</p>",
            7,
        ),
        (
            "<p>This is some content. 3 to 5+ years of React experience and 7+ years as a frontend developer</p>",
            7,
        ),
        (
            "<p>This is some content. 3 to 5+ years of React experience and 1 years as a frontend developer</p>",
            3,
        ),
        (
            "<p>This is some content.At least two years of experience working in react js</p>",
            2,
        ),
        ("<p>This is some content. Between eight and ten years of experience</p>", 8),
    ],
)
@pytest.mark.asyncio()
async def test_parse_years_of_experience(qualifications, expectation) -> None:
    with patch(
        "artemis.services.posting_parsing.years_of_experience.extract_metadata_using_openai",
        return_value={"years_of_experience": expectation},
    ):
        assert (
            await parse_years_of_experience(
                qualifications,
                link_href="foo",
            )
            == expectation
        )


@pytest.mark.asyncio()
async def test_parse_salary__canonical(posting_html_content: str) -> None:
    with patch(
        "artemis.services.posting_parsing.salary.extract_metadata_using_openai",
        return_value={},
    ):
        assert await parse_salary(
            posting_html_content,
            schemas.Salary(minimum=100000, maximum=200000),
            link_href="foo",
        ) == schemas.Salary(minimum=100000, maximum=200000)


@pytest.mark.parametrize(
    "minimum,maximum",
    [
        (100000, None),
        (None, 200000),
        (None, None),
    ],
)
@pytest.mark.asyncio()
async def test_parse_salary__canonical__nones(
    posting_html_content: str, minimum, maximum
) -> None:
    with patch(
        "artemis.services.posting_parsing.salary.extract_metadata_using_openai",
        return_value={},
    ):
        assert (
            await parse_salary(
                posting_html_content,
                schemas.Salary(minimum=minimum, maximum=maximum),
                link_href="foo",
            )
            is None
        )


@pytest.mark.asyncio()
async def test_parse_salary__no_openai_call() -> None:
    with patch(
        "artemis.services.posting_parsing.salary.extract_metadata_using_openai",
        return_value={"minimum": 100_000, "maximum": 200_000},
    ) as mock_extract_metadata_using_openai:
        assert await parse_salary(
            "<p>The salary range for this role is 100,000 to 200,000 USD</p>",
            schemas.Salary(),
            link_href="foo",
        ) == schemas.Salary(minimum=100_000, maximum=200_000)

        """If only one of the minimum or maximum is provided, the other should be set to the canonical salary"""
        assert await parse_salary(
            "<p>The salary range for this role is 100,000 to 200,000 USD</p>",
            schemas.Salary(minimum=100_000),
            link_href="foo",
        ) == schemas.Salary(minimum=100_000, maximum=200_000)

        """Job posting salary parsed from OpenAI should not take precedence over the canonical salary"""
        assert await parse_salary(
            "<p>The salary range for this role is 100,000 to 200,000 USD</p>",
            schemas.Salary(minimum=125_000),
            link_href="foo",
        ) == schemas.Salary(minimum=100_000, maximum=200_000)

        assert await parse_salary(
            "<p>The salary range for this role is 100,000 to 200,000 USD</p>",
            schemas.Salary(maximum=200_000),
            link_href="foo",
        ) == schemas.Salary(minimum=100_000, maximum=200_000)

        mock_extract_metadata_using_openai.assert_not_called()


@pytest.mark.asyncio()
async def test_parse_salary__openai() -> None:
    with patch(
        "artemis.services.posting_parsing.salary.extract_metadata_using_openai",
        return_value={"minimum": 100_000, "maximum": 200_000},
    ) as mock_extract_metadata_using_openai:
        assert await parse_salary(
            "<p>The salary range for this role is between 100,000 n' 200,000 USD</p>",
            schemas.Salary(maximum=200_000),
            link_href="foo",
        ) == schemas.Salary(minimum=100_000, maximum=200_000)

        mock_extract_metadata_using_openai.assert_called_once()


@pytest.mark.parametrize(
    "work_environment,expectation",
    [
        ("remote", 1),
        ("hybrid", 2),
        ("onsite", 3),
        ("on-site", 3),
        ("on site", 3),
        ("on_site", 3),
    ],
)
@pytest.mark.asyncio()
async def test_parse_work_environment__canonical(
    work_environment,
    expectation,
    work_environment_options: list[WorkEnvironment],
    posting_html_content: str,
) -> None:
    with patch(
        "artemis.services.posting_parsing.work_environment.extract_metadata_using_openai",
        return_value={},
    ):
        assert (
            await parse_work_environment(
                title="This is a job",
                posting_html_content=posting_html_content,
                work_environment=schemas.WorkEnvironment(
                    work_environment=work_environment
                ),
                work_environment_options=work_environment_options,
                city="",
                link_href="foo",
            )
            == expectation
        )


@pytest.mark.asyncio()
async def test_parse_work_environment__openai(
    work_environment_options: list[WorkEnvironment], posting_html_content: str
) -> None:
    with patch(
        "artemis.services.posting_parsing.work_environment.extract_metadata_using_openai",
        return_value={"work_environment": "remote"},
    ) as mock_extract_metadata_using_openai:
        work_environment = schemas.WorkEnvironment()

        result = await parse_work_environment(
            title="This is a job",
            posting_html_content=posting_html_content,
            work_environment=work_environment,
            work_environment_options=work_environment_options,
            city="",
            link_href="foo",
        )

        assert result == 1
        mock_extract_metadata_using_openai.assert_called_once()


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


@pytest.mark.parametrize("return_value", [{}, {"work_environment": None}])
@pytest.mark.asyncio()
async def test_parsing__openai_failure(
    return_value: Optional[dict[str, str]],
    work_environment_options: list[WorkEnvironment],
    posting_html_content: str,
) -> None:
    with patch(
        "artemis.services.posting_parsing.work_environment.extract_metadata_using_openai",
        return_value=return_value,
    ) as mock_extract_metadata_using_openai:
        work_environment = schemas.WorkEnvironment()

        result = await parse_work_environment(
            title="This is a job",
            posting_html_content=posting_html_content,
            work_environment=work_environment,
            work_environment_options=work_environment_options,
            city="",
            link_href="foo",
        )

        assert result is None
        mock_extract_metadata_using_openai.assert_called_once()


@pytest.mark.parametrize(
    "json",
    [
        {},
        None,
        "",
    ],
)
@pytest.mark.asyncio()
async def test_openai_failure_response_handling_with_response(json) -> None:
    with patch(
        "artemis.services.posting_parsing.core.client.chat.completions.create",
        new_callable=AsyncMock,
        return_value=openai.types.chat.chat_completion.ChatCompletion(
            choices=[
                openai.types.chat.chat_completion.Choice(
                    message=openai.types.chat.chat_completion.ChatCompletionMessage(
                        content=dumps(json), role="assistant"
                    ),
                    finish_reason="stop",
                    index=0,
                )
            ],
            id="foo",
            created=0,
            model="gpt-5-nano",
            object="chat.completion",
        ),
    ) as mock_chat_completion:
        result = await core.extract_metadata_using_openai(
            content="foo",
            prompt="bar",
            json_response_format="baz",
            link_href="foo",
        )

        assert not result
        mock_chat_completion.assert_called_once()


@pytest.mark.asyncio()
async def test_openai_failure_response_handling() -> None:
    with patch(
        "artemis.services.posting_parsing.core.client.chat.completions.create",
        new_callable=AsyncMock,
        side_effect=openai.OpenAIError("A foo went wrong"),
    ) as mock_chat_completion:
        with pytest.raises(openai.OpenAIError):
            result = await core.extract_metadata_using_openai(
                content="foo",
                prompt="bar",
                json_response_format="baz",
                link_href="foo",
            )

            assert not result
            mock_chat_completion.assert_called_once()


@pytest.mark.parametrize(
    "html_content,filter,expectation",
    [
        (
            "<p>ten years</p><p>5 years</p>, <p>foo</p>",
            core.contains_number,
            ["ten years", "5 years"],
        ),
        (
            "<p>ten years</p><p>5 years</p>, <p>foo</p>",
            core.contains_salary_keyword,
            [],
        ),
        (
            "<p>ten years of experience</p><p>5 years</p>, <p>foo</p>",
            core.contains_years_of_experience_keyword,
            ["ten years of experience"],
        ),
    ],
)
@pytest.mark.asyncio()
async def test_extract_relevant_html_sections(
    html_content, filter, expectation
) -> None:
    assert core.extract_relevant_html_sections(html_content, filter) == expectation


@pytest.mark.parametrize(
    "sentences,filters,expectation",
    [
        (
            ["Ten years.", "5 years.", "No years."],
            [core.contains_number],
            "Ten years. 5 years.",
        ),
        (
            ["We pay $100 / year.", "We pay every month."],
            [core.contains_salary_keyword],
            "We pay $100 / year.",
        ),
    ],
)
@pytest.mark.asyncio()
async def test_extract_relevant_sentences(sentences, filters, expectation) -> None:
    assert core.extract_relevant_sentences(sentences, filters) == expectation


@pytest.mark.asyncio()
async def test_years_of_experience_special_cases() -> None:
    result = core.extract_relevant_html_sections(
        posting_html_content="<p><strong>Summary</strong></p><p>Pressed Roots is the first silk blow-out bar specializing in textured hair. Combining certified textured hair expertise, nurturing care for hair health, and true luxury hospitality touches, we aim to break down the barriers that have held women of color back from feeling their best. In our hands, a simple blow-out becomes an affordable mini-luxury that not only makes our clients feel uniquely beautiful but will forever change the standards of the beauty industry.</p><p><strong>Description</strong></p><p>Pride. Growth. Beauty. Community. Welcome to a new way to work. </p> <p>At Pressed Roots, our Assistant Studio Managers are entrusted to serve as a liaison for clients, employees, and the Store Manager, while also assisting with leadership tasks and operational responsibilities at the front desk. You will also master the knowledge and skills needed to eventually run your own Pressed Roots franchise, cultivate new business, and develop a team.</p><ul> <li>Report directly to the Studio Manager and assist with leadership tasks</li> <li>Serve as liaison amongst clients, employees, and studio manager</li> <li>Mentor, guide, and inspire all employees (stylists &amp; front desk) on a daily basis</li> <li>Organize and execute studio flow between Clients and staff in a positive manner</li> <li>Serve as subject matter expert in the reservation system</li> </ul><ul> <li>Represent and lead from Pressed Roots Core Values</li> <li>Fill in for Studio Manager in time of absence </li> </ul><ul><li>Invest time in your people. Identify and mentor the future leaders of our organization.</li></ul><ul><li>Coach and give feedback as necessary for all team members, ensuring Pressed Roots standards are being met at all times.</li></ul><ul><li>Build relationships with Pressed Roots’ clientele, ensuring that our clients experience only the best every visit.</li></ul><ul><li>Help to maximize the studio's financial potential.</li></ul><ul><li>Understand and assist with optimizing your shop's P&amp;L.</li></ul><ul><li>Work with Studio Manager to resolve employee relations and customer issues ensuring the company is protected against liability with a mindfulness of studio morale and culture.</li></ul><ul> <li>Perform daily and weekly inventory, and maintain ordering levels.</li> <li>Perform weekly reports on salon effectiveness and efficiency - including pulling and distributing weekly stylist reports.</li> <li>Other duties as assigned by management.</li> </ul><p><strong>Qualifications</strong></p><ul> <li>Bachelor's Degree preferred OR 2-4 years of equivalent experience in working as an assistant manager and/or leading a team</li> <li>Proven record of leadership experience and success in the role</li> </ul><ul><li>Experience in a fast paced service environment</li></ul><ul><li>Consistently delivers remarkable customer service and has a genuine passion for quality</li></ul><ul><li>Advanced experience in recruiting, onboarding, and developing a team</li></ul><ul><li>Inventory management and scheduling experience</li></ul><ul><li>Proven track record in growing sales</li></ul><ul><li>Salon experience and/or cosmetology license preferred, but not required</li></ul><ul><li>Pressed Roots follows all applicable federal, state and local laws in regards to background checks.</li></ul><p><strong>Requirements</strong></p><p>Must have flexible schedule to allow nights and weekends, cosmetology license, and a minimum of 1 year experience in leadership. </p>",
        filter=core.contains_years_of_experience_keyword,
    )

    sentences = core.extract_relevant_sentences(content=result, filters=[])

    tokenized = sent_tokenize(sentences)

    assert (
        "Bachelor's Degree preferred OR 2-4 years of equivalent experience in working as an assistant manager and/or leading a team."
        in tokenized
    )
    assert (
        "Must have flexible schedule to allow nights and weekends, cosmetology license, and a minimum of 1 year experience in leadership."
        in tokenized
    )
    assert len(tokenized) == 2


@pytest.mark.parametrize(
    "input",
    [
        "Remote/US",
        "Remote,US",
        "Remote-US",
        "Remote",
        "Remote Work",
        "Anywhere",
        "Anywhere (US)",
    ],
)
@pytest.mark.asyncio()
async def test_remote_parsing_edge_cases(
    work_environment_options: list[WorkEnvironment],
    input: str,
) -> None:
    with patch(
        "artemis.services.posting_parsing.work_environment.extract_metadata_using_openai",
        return_value={},
    ):
        assert (
            await parse_work_environment(
                title="This is a job",
                posting_html_content="This is a job",
                work_environment=schemas.WorkEnvironment(work_environment=input),
                work_environment_options=work_environment_options,
                city="",
                link_href="foo",
            )
            == 1
        )


@pytest.mark.asyncio()
async def test_greenhouse_remote_hybrid_edge_case(
    work_environment_options: list[WorkEnvironment],
) -> None:
    with patch(
        "artemis.services.posting_parsing.work_environment.extract_metadata_using_openai",
        return_value={},
    ) as mock_openai_call:
        parse_result = await parse_work_environment(
            title="Staff Product Designer, Frameworks (Hybrid)",
            work_environment=schemas.WorkEnvironment(work_environment=""),
            work_environment_options=work_environment_options,
            city="",
            posting_html_content="This is a job posting",
            link_href="foo",
        )

        mock_openai_call.assert_not_called()
        assert parse_result == 2
