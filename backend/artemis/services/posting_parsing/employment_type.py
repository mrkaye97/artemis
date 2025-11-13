import re
from uuid import UUID

from nltk import word_tokenize  # type: ignore

from artemis.common.core import extract_text_from_html, map_coalesce
from artemis.db.models import EmploymentType as EmploymentTypeModel
from artemis.types.internal.crud.preferences import EmploymentType
from artemis.types.internal.posting_parsing import (
    EmploymentType as EmploymentTypeParser,
)


async def match_employment_type_to_id(
    employment_type: str, employment_type_options: list[EmploymentTypeModel]
) -> UUID | None:
    for option in employment_type_options:
        if re.sub("[^a-z]", "", option.name.lower()) == employment_type.lower():
            return option.id

    return None


async def match_employment_type_to_internship_keywords(
    employment_type: EmploymentTypeParser,
    posting_html_content: str,
    job_title_words: list[str],
    title: str,
    employment_type_options: list[EmploymentTypeModel],
) -> UUID | None:
    if "intern" in job_title_words:
        return await match_employment_type_to_id("internship", employment_type_options)
    elif "internship" in job_title_words:
        return await match_employment_type_to_id("internship", employment_type_options)
    elif "co-op" in job_title_words:
        return await match_employment_type_to_id("internship", employment_type_options)
    else:
        return None


async def match_employment_type_to_initial_type(
    employment_type: EmploymentTypeParser,
    posting_html_content: str,
    job_title_words: list[str],
    title: str,
    employment_type_options: list[EmploymentTypeModel],
) -> UUID | None:
    if employment_type.employment_type:
        initial_match = await match_employment_type_to_id(
            employment_type.employment_type, employment_type_options
        )

        if initial_match:
            return initial_match

    return None


async def match_employment_type_to_keywords(
    employment_type: EmploymentTypeParser,
    posting_html_content: str,
    job_title_words: list[str],
    title: str,
    employment_type_options: list[EmploymentTypeModel],
) -> UUID | None:
    posting_text = extract_text_from_html(posting_html_content) or ""
    posting_text_words = word_tokenize(posting_text.lower(), "english")

    if "parttime" in job_title_words:
        parsed_employment_type = "parttime"
    elif "contract" in job_title_words:
        parsed_employment_type = "contract"
    elif "fulltime" in job_title_words:
        parsed_employment_type = "fulltime"
    elif "permanent" in job_title_words:
        parsed_employment_type = "fulltime"
    elif "intern" in posting_text_words:
        parsed_employment_type = "internship"
    elif "internship" in posting_text_words:
        parsed_employment_type = "internship"
    else:
        parsed_employment_type = "fulltime"

    return await match_employment_type_to_id(
        parsed_employment_type, employment_type_options
    )


async def parse_employment_type(
    posting_html_content: str,
    employment_type: EmploymentTypeParser,
    title: str,
    employment_type_options: list[EmploymentType],
) -> UUID | None:
    job_title_words = word_tokenize(title.lower(), "english")

    parsers = [
        match_employment_type_to_internship_keywords,
        match_employment_type_to_initial_type,
        match_employment_type_to_keywords,
    ]

    return await map_coalesce(
        parsers,
        employment_type=employment_type,
        posting_html_content=posting_html_content,
        job_title_words=job_title_words,
        title=title,
        employment_type_options=employment_type_options,
    )
