from artemis.services.posting_parsing.core import (
    contains_benefits_keyword,
    contains_number,
    contains_salary_keyword,
    contains_years_of_experience_keyword,
    extract_individual_numbers,
    extract_metadata_using_claude,
    extract_ranges,
    extract_relevant_html_sections,
    extract_relevant_sentences,
    maybe_max,
    parse_maybe_int,
    remove_range_stopchars,
)


async def parse_years_of_experience(
    posting_html_content: str, link_href: str, years_of_experience: int | None = None
) -> int | None:
    if years_of_experience:
        return years_of_experience

    sections_with_years_of_experience_keyword = extract_relevant_html_sections(
        posting_html_content=posting_html_content,
        filter=contains_years_of_experience_keyword,
    )

    sentences = extract_relevant_sentences(
        sections_with_years_of_experience_keyword,
        filters=[
            lambda x: len(x) > 10,
            contains_years_of_experience_keyword,
            lambda x: not contains_salary_keyword(x),
            contains_number,
            lambda x: not contains_benefits_keyword(x),
        ],
    )

    sentences_without_stopchars = remove_range_stopchars(sentences)

    years_of_experience_ranges = extract_ranges(sentences_without_stopchars)

    ## For each range we parse, remove the corresponding text from the
    ## original string so we don't match it again later
    if sentences_without_stopchars:
        for low, high in years_of_experience_ranges:
            sentences_without_stopchars = sentences_without_stopchars.replace(
                f"{low}-{high}", ""
            )

    individual_numbers = extract_individual_numbers(sentences_without_stopchars)

    ## Loop through the ranges and pick the biggest of the lower bounds
    ## E.g. if we have a posting with experience requirements like:
    ## 2-4 years of React experience
    ## 3-5 years of experience as a developer
    ## We want to extract 3, since it's the true minimum required experience.
    ## This corresponds to the maximum of the lower bounds of all the ranges.
    max_from_yoe_ranges = maybe_max([low for low, _ in years_of_experience_ranges])
    max_from_individual_numbers = maybe_max([x for x in individual_numbers if x < 20])

    ## Finally, if we end up with `-999` for both the ranges and the individual numbers,
    ## we should fall back to trying to use Claude to parse
    if max_from_individual_numbers is None and max_from_yoe_ranges is None:
        if not sections_with_years_of_experience_keyword:
            sections_with_years_of_experience_keyword = extract_relevant_html_sections(
                posting_html_content=posting_html_content,
                filter=lambda x: contains_number(x)
                and not contains_salary_keyword(x)
                and not contains_benefits_keyword(x)
                and ("experience" in x.lower() or "year" in x.lower()),
            ) + extract_relevant_html_sections(
                posting_html_content=posting_html_content,
                filter=lambda x: "experience" in x.lower() or "year" in x.lower(),
            )

        if not sentences:
            sentences = extract_relevant_sentences(
                sections_with_years_of_experience_keyword,
                filters=[
                    lambda x: len(x) > 10,
                    lambda x: not contains_salary_keyword(x),
                    contains_number,
                    lambda x: not contains_benefits_keyword(x),
                ],
            )

        claude_response = await extract_metadata_using_claude(
            content=sentences,
            prompt="The job's minimum years of experience required. This should be an integer. If the posting specifies a range, please return the minimum. If the job does not explicitly state how many years of experience are required, return null.",
            json_schema_properties={
                "years_of_experience": {"type": ["integer", "null"]}
            },
            link_href=link_href,
        )

        if not claude_response:
            return None

        return parse_maybe_int(claude_response.get("years_of_experience"))

    ## Otherwise, pick the max of the two numbers we parsed out
    else:
        return maybe_max([max_from_individual_numbers, max_from_yoe_ranges])
