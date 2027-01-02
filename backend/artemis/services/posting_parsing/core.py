import re
from typing import Literal, Sequence
from uuid import UUID

from nltk import ngrams, word_tokenize  # type: ignore

from artemis.common.core import extract_text_from_html
from artemis.config import settings
from artemis.services.claude import claude_client
from artemis.telemetry.logging.logger import logger
from artemis.types.internal.crud.preferences import (
    EmploymentType,
    JobTitleSynonym,
    WorkEnvironment,
)
from artemis.types.internal.posting_parsing import JobPosting, Salary
from artemis.types.shared import BaseModel

SYSTEM_PROMPT = """
You extract structured data from job postings.

Use the whole posting. The job board's own fields come first and are usually right, but the title and description win when they clearly disagree, such as an internship listed as full time.

- salary_minimum, salary_maximum: The annual base salary in whole US dollars, without bonuses, commission or equity. If pay varies by location or level, use the lowest minimum and the highest maximum. If there's only one number, it's the minimum. Use null for hourly pay, other currencies, or when no base salary is stated.
- years_of_experience: The minimum number of years of professional experience required. Use the lower end of a range. If several requirements state years, use the largest. Ignore preferred or nice-to-have qualifications, and years that describe the company. Use null if no number is stated.
- work_environment: "remote" if the job can be done fully remotely, "hybrid" if it mixes remote and in-person work, "onsite" otherwise. If the posting doesn't say, use "onsite". A company describing itself as remote-friendly is not enough if this job requires office days.
- employment_type: Use "fulltime" if the posting doesn't say.
"""


class PostingMetadata(BaseModel):
    salary_minimum: int | None
    salary_maximum: int | None
    years_of_experience: int | None
    work_environment: Literal["remote", "hybrid", "onsite"]
    employment_type: Literal["fulltime", "internship", "parttime", "contract"]


def format_posting_for_claude(posting: JobPosting) -> str:
    return f"""
Title: {posting.text}
Location: {posting.city or "not given"}
Work environment: {posting.work_environment.work_environment or "not given"}
Employment type: {posting.employment_type.employment_type or "not given"}
Salary: {posting.salary.minimum or "not given"} to {posting.salary.maximum or "not given"}

{extract_text_from_html(posting.content__html) or ""}
"""


async def extract_posting_metadata(posting: JobPosting) -> PostingMetadata | None:
    if not settings.llm_parsing_enabled:
        return PostingMetadata(
            salary_minimum=posting.salary.minimum,
            salary_maximum=posting.salary.maximum,
            years_of_experience=None,
            work_environment=posting.work_environment.work_environment or "onsite",
            employment_type=posting.employment_type.employment_type or "fulltime",
        )

    response = await claude_client.messages.parse(
        model=settings.claude_model,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": format_posting_for_claude(posting)}],
        output_config={"effort": "low"},
        output_format=PostingMetadata,
    )

    if response.stop_reason != "end_turn" or not response.parsed_output:
        logger.warning(
            f"Claude stopped with {response.stop_reason} while parsing {posting.href}"
        )
        return None

    metadata = response.parsed_output

    ## Salary's validators drop amounts that can't be annual salaries
    salary = (
        posting.salary
        if posting.salary.minimum and posting.salary.maximum
        else Salary(minimum=metadata.salary_minimum, maximum=metadata.salary_maximum)
    )

    return metadata.model_copy(
        update={"salary_minimum": salary.minimum, "salary_maximum": salary.maximum}
    )


def find_option_id_by_name(
    name: str, options: Sequence[WorkEnvironment | EmploymentType]
) -> UUID | None:
    for option in options:
        if re.sub("[^a-z]", "", option.name.lower()) == name:
            return option.id

    return None


def parse_job_title(
    title: str, job_title_options: list[JobTitleSynonym]
) -> UUID | None:
    title_words = word_tokenize(re.sub(r"[^a-z0-9 ]", "", title.lower()))

    for option in job_title_options:
        option_words = word_tokenize(re.sub(r"[^a-z0-9 ]", "", option.name.lower()))

        for ngram in ngrams(title_words, len(option_words)):
            ngram_list = list(ngram)

            if option_words == ngram_list:
                return option.id

    return None
