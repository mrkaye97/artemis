from typing import Literal, cast
from uuid import UUID

from nltk import word_tokenize  # type: ignore

from artemis.common.core import map_coalesce
from artemis.db.models import WorkEnvironment as WorkEnvironmentModel
from artemis.services.posting_parsing.core import (
    contains_salary_keyword,
    contains_work_environment_keyword,
    extract_metadata_using_claude,
    extract_relevant_html_sections,
    extract_relevant_sentences,
    parse_maybe_str,
)
from artemis.types.internal.crud.preferences import WorkEnvironment
from artemis.types.internal.posting_parsing import (
    WorkEnvironment as WorkEnvironmentParser,
)


def match_work_environment_to_id(
    work_environment: str, work_environment_options: list[WorkEnvironmentModel]
) -> UUID | None:
    for option in work_environment_options:
        if option.name.lower().replace(" ", "") == work_environment:
            return option.id

    return None


async def use_initial_work_environment(
    work_environment: WorkEnvironmentParser,
    posting_html_content: str,
    link_href: str,
    city: str | None,
    work_environment_options: list[WorkEnvironmentModel],
    title: str,
) -> UUID | None:
    if work_environment.work_environment:
        initial_match = match_work_environment_to_id(
            work_environment.work_environment, work_environment_options
        )

        if initial_match:
            return initial_match

    return None


async def match_work_environment_to_keywords(
    work_environment: WorkEnvironmentParser,
    posting_html_content: str,
    link_href: str,
    city: str | None,
    work_environment_options: list[WorkEnvironmentModel],
    title: str,
) -> UUID | None:
    if "#li-remote" in posting_html_content.lower():
        return match_work_environment_to_id("remote", work_environment_options)
    elif "#li-hybrid" in posting_html_content.lower():
        return match_work_environment_to_id("hybrid", work_environment_options)
    elif "#li-onsite" in posting_html_content.lower():
        return match_work_environment_to_id("onsite", work_environment_options)
    elif "remote" in word_tokenize(title.lower()):
        return match_work_environment_to_id("remote", work_environment_options)
    elif "hybrid" in word_tokenize(title.lower()):
        return match_work_environment_to_id("hybrid", work_environment_options)
    elif "anywhere" in word_tokenize(title.lower()):
        return match_work_environment_to_id("remote", work_environment_options)
    else:
        return None


async def extract_work_environment_using_claude(
    work_environment: WorkEnvironmentParser,
    posting_html_content: str,
    link_href: str,
    city: str | None,
    work_environment_options: list[WorkEnvironmentModel],
    title: str,
) -> UUID | None:
    sections_with_work_environment_keyword = extract_relevant_html_sections(
        posting_html_content=posting_html_content,
        filter=contains_work_environment_keyword,
    )

    sentences = extract_relevant_sentences(
        sections_with_work_environment_keyword,
        filters=[
            lambda x: len(x) > 10,
            contains_work_environment_keyword,
            lambda x: not contains_salary_keyword(x),
        ],
    )

    claude_response = await extract_metadata_using_claude(
        content=sentences,
        prompt="The job's work environment, which should be one of the following: remote, hybrid, or onsite. Please map the result to one of these three fields. For example: `telecommuting` means `remote`.",
        json_schema_properties={
            "work_environment": {
                "type": ["string", "null"],
                "enum": ["remote", "hybrid", "onsite", None],
            }
        },
        link_href=link_href,
    )

    if city and not claude_response:
        return match_work_environment_to_id(
            "onsite", work_environment_options=work_environment_options
        )

    result = WorkEnvironmentParser(
        work_environment=cast(
            Literal["hybrid", "onsite", "remote"] | None,
            parse_maybe_str(
                cast(
                    Literal["hybrid", "onsite", "remote"] | None,
                    claude_response.get("work_environment"),
                )
            ),
        )
    )

    ## If we don't detect something to indicate the job is remote or
    ## hybrid, we should default to onsite
    if city and not result.work_environment:
        return match_work_environment_to_id(
            "onsite", work_environment_options=work_environment_options
        )
    elif not result.work_environment:
        return None

    parse_result = match_work_environment_to_id(
        result.work_environment, work_environment_options
    )

    if not parse_result and city:
        return match_work_environment_to_id(
            "onsite", work_environment_options=work_environment_options
        )

    return parse_result


async def parse_work_environment(
    title: str,
    posting_html_content: str,
    work_environment: WorkEnvironmentParser,
    link_href: str,
    work_environment_options: list[WorkEnvironment],
    city: str | None = None,
) -> UUID | None:
    parsers = [
        use_initial_work_environment,
        match_work_environment_to_keywords,
        extract_work_environment_using_claude,
    ]

    return await map_coalesce(
        parsers,
        work_environment=work_environment,
        posting_html_content=posting_html_content,
        link_href=link_href,
        city=city,
        work_environment_options=work_environment_options,
        title=title,
    )
