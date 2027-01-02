from artemis.common.core import map_coalesce
from artemis.services.posting_parsing.core import (
    contains_number,
    contains_salary_keyword,
    extract_metadata_using_claude,
    extract_ranges,
    extract_relevant_html_sections,
    extract_relevant_sentences,
    parse_maybe_int,
    remove_range_stopchars,
)
from artemis.types.internal.posting_parsing import Salary


async def use_existing_salary(
    posting_html_content: str,
    salary: Salary,
    link_href: str,
) -> Salary | None:
    if not salary.minimum or not salary.maximum:
        return None

    return salary


def add_range_keywords_to_sentences(
    salary: Salary,
    sentences: str | None,
) -> str | None:
    if not sentences:
        return None

    if salary.minimum:
        sentences += f". The minimum salary is {salary.minimum}"

    if salary.maximum:
        sentences += f". The maximum salary is {salary.maximum}"

    return sentences


def create_salary_sentences(posting_html_content: str, salary: Salary) -> str | None:
    sections_with_salary_keyword = extract_relevant_html_sections(
        posting_html_content=posting_html_content,
        filter=contains_salary_keyword,
    )

    sentences = extract_relevant_sentences(
        sections_with_salary_keyword,
        filters=[
            lambda x: len(x) > 10,
            contains_number,
            contains_salary_keyword,
        ],
    )

    return add_range_keywords_to_sentences(sentences=sentences, salary=salary)


async def extract_salary_range_with_regex(
    posting_html_content: str,
    salary: Salary,
    link_href: str,
) -> Salary | None:
    sentences = create_salary_sentences(
        posting_html_content=posting_html_content,
        salary=salary,
    )

    ranges = extract_ranges(remove_range_stopchars(sentences))

    if len(ranges) == 1:
        return Salary(
            minimum=ranges[0][0],
            maximum=ranges[0][1],
        )

    if len(ranges) > 1:
        minima = [r[0] for r in ranges]
        maxima = [r[1] for r in ranges]

        if max(minima) == 0 or max(maxima) == 0:
            return None

        if (
            min(minima) / max(minima) > 0.25
            and min(maxima) / max(maxima) > 0.25
            and min(minima) > 40_000
            and max(maxima) < 1_000_000
        ):
            return Salary(
                minimum=min(minima),
                maximum=max(maxima),
            )

    return None


async def extract_salary_range_with_claude(
    posting_html_content: str,
    salary: Salary,
    link_href: str,
) -> Salary | None:
    sentences = create_salary_sentences(
        posting_html_content=posting_html_content,
        salary=salary,
    )

    claude_response = await extract_metadata_using_claude(
        content=sentences,
        prompt="The job's salary range. If only one number is specified, that is the minimum.",
        json_schema_properties={
            "minimum": {"type": ["integer", "null"]},
            "maximum": {"type": ["integer", "null"]},
        },
        link_href=link_href,
    )

    if not claude_response:
        return None

    return Salary(
        minimum=parse_maybe_int(claude_response.get("minimum")),
        maximum=parse_maybe_int(claude_response.get("maximum")),
    )


async def parse_salary(
    posting_html_content: str, salary: Salary, link_href: str
) -> Salary | None:
    parsers = [
        use_existing_salary,
        extract_salary_range_with_regex,
        extract_salary_range_with_claude,
    ]

    return await map_coalesce(
        parsers,
        posting_html_content=posting_html_content,
        salary=salary,
        link_href=link_href,
    )
