import json
import re
from typing import Any, Callable, cast
from uuid import UUID

import instructor  # type: ignore[import-untyped]
from bs4 import BeautifulSoup, NavigableString, Tag
from nltk import ngrams, sent_tokenize, word_tokenize  # type: ignore
from openai import AsyncOpenAI
from openai.types.shared_params import ResponseFormatJSONObject

from artemis.common.core import deduplicate_list
from artemis.config import settings
from artemis.types.internal.crud.preferences import JobTitleSynonym

client = instructor.patch(AsyncOpenAI(api_key=settings.openai_api_key))

NUMBER_TO_DIGIT_MAP = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
}


async def extract_metadata_using_openai(
    content: str | None, prompt: str, json_response_format: str, link_href: str
) -> dict[str, str | int]:
    if not content:
        return {}

    if len(content) > 1000:
        return {}

    if not content.strip() or content == r"{}":
        return {}

    sentences = [sentence.rstrip(".").strip() for sentence in sent_tokenize(content)]
    content = " ".join(deduplicate_list(sentences))

    system_prompt = """
        You are a job posting parsing expert. Please extract the following information from these portions of a job posting: {prompt}

        Return your response as a JSON formatted like this:

        {json_response_format}

        If you can't find the matching information, just return `null`.
    """.format(
        prompt=prompt, json_response_format=json_response_format
    )

    completion = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": system_prompt,
            },
            {"role": "user", "content": content},
        ],
        response_format=ResponseFormatJSONObject(type="json_object"),
    )

    result = completion.choices[0].message.content

    if not result:
        return {}

    try:
        parsed = cast(dict[str, str | int], json.loads(result))

        return parsed
    except json.JSONDecodeError:
        return {}


def extract_relevant_html_sections(
    posting_html_content: str, filter: Callable[[str], bool]
) -> list[str]:
    soup = BeautifulSoup(posting_html_content, features="html.parser")

    list_items: list[str] = []

    ## Extract any <li> elements (list items) and append them to the list
    for li in soup.find_all("li"):
        if filter(li.get_text()):
            list_items.append(li.get_text().strip())

        li.decompose()

    ## Extract any <br> elements (line breaks) and append their content to the list
    for br in soup.find_all("br"):
        next_sibling = br.next_sibling
        if not (next_sibling and isinstance(next_sibling, NavigableString)):
            br.decompose()
            continue

        next_next_sibling = next_sibling.next_sibling
        if (
            next_next_sibling
            and isinstance(next_next_sibling, Tag)
            and next_next_sibling.name == "br"
        ):
            text = str(next_next_sibling).strip()
            if text:
                list_items.append(text)

        br.decompose()

    ## Get everything else in the soup that matches the filter
    for x in soup.find_all(lambda x: filter(x.get_text())):
        x_text = x.get_text().replace(".", ". ").strip()
        if x_text:
            list_items.append(x_text)

    ## Get everything that's left that matches the filter and deduplicate
    untokenized = deduplicate_list([x.strip() for x in list_items if filter(x)])

    return [
        x.rstrip(".") for x in sent_tokenize(". ".join(untokenized).replace("\n", ". "))
    ]


def extract_relevant_sentences(
    content: list[str], filters: list[Callable[[str], bool]]
) -> str | None:
    if not content:
        return None

    sentences = [
        s.strip().rstrip(".").strip() + "."
        for s in content
        if all([f(s) for f in filters])
    ]

    return " ".join(deduplicate_list(sent_tokenize(" ".join(sentences))))


def contains_number(text: str) -> bool:
    if any(char.isdigit() for char in text) and "gpt" not in text.lower():
        return True

    for word in word_tokenize(text.lower()):
        if any(word == spelled.lower() for spelled in NUMBER_TO_DIGIT_MAP):
            return True

    return False


def contains_salary_keyword(text: str) -> bool:
    return (
        "salary" in text.lower()
        or "compensation" in text.lower()
        or "pay" in text.lower()
    ) and ("$" in text.lower() or "dollar" in text.lower() or "usd" in text.lower())


def contains_benefits_keyword(text: str) -> bool:
    words = word_tokenize(text.lower())
    return (
        "pto" in words
        or "time off" in words
        or "vacation" in words
        or "benefit" in words
        or "benefits" in words
        or "weeks off" in text.lower()
        or "401k" in words
        or "matching" in words
        or "stock" in words
        or "equity" in words
        or "parental leave" in text.lower()
        or "paternity leave" in text.lower()
        or "maternity leave" in text.lower()
        or "holiday" in words
        or "holidays" in words
        or "sick" in words
    )


def contains_work_environment_keyword(tag: str) -> bool:
    return any(
        [
            x in tag.lower()
            for x in [
                "remote",
                "hybrid",
                "onsite",
                "on-site",
                "on site",
                "in-person",
                "in person",
                "in office",
                "in-office",
                "work from home",
                "telecommut",
            ]
        ]
    )


def parse_maybe_int(x: Any) -> int | None:
    if not x:
        return None

    try:
        return int(x)
    except ValueError:
        return None


def parse_maybe_str(x: Any) -> str | None:
    if not x:
        return None

    try:
        return str(x)
    except ValueError:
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


def contains_years_of_experience_keyword(tag: str) -> bool:
    return (
        "experience" in tag.lower()
        and "year" in tag.lower()
        and not contains_salary_keyword(tag.lower())
    )


def remove_range_stopchars(sentences: str | None) -> str | None:
    ## First, replace any cruft in the string that could make
    ## parsing ranges difficult, such as separators like commas, semicolons,
    ## and the word "to"
    if not sentences:
        return None

    with_replacements = sentences.lower()
    for spelled, digits in NUMBER_TO_DIGIT_MAP.items():
        with_replacements = with_replacements.replace(
            " " + spelled + " ", " " + str(digits) + " "
        )

    return re.sub(
        r"(,|;|:|\s+|\$)",
        "",
        with_replacements.replace(" to ", "-")
        .replace(" and ", "-")
        .replace("\u2014", "-"),
    )


def extract_ranges(sentences: str | None) -> list[tuple[int, int]]:
    if not sentences:
        return []

    ## Next, parse each range into a tuple of (lo, hi)
    salary_ranges = [
        (int(float(start)), int(float(end)))
        for start, end in re.findall(
            r"(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)", sentences
        )
    ]

    ## Finally, we remove any ranges where the upper bound is less
    ## than the lower bound, since these are probably parsing failures
    return [r for r in salary_ranges if r[0] <= r[1]]


def extract_individual_numbers(sentences: str | None) -> list[int]:
    if not sentences:
        return []

    return [int(num) for num in re.findall(r"(?<!\d)(\d+)(?!\d)", sentences)]


def maybe_max(xs: list[int | None]) -> int | None:
    if not xs:
        return None

    non_none_xs = [x for x in xs if x is not None]

    if not non_none_xs:
        return None

    return max(non_none_xs)


def pretty_format_number(n: int) -> str:
    return "{:,}".format(n)


def parse_company_size(lower_bound: int | None, upper_bound: int | None) -> str | None:
    if not upper_bound or not lower_bound:
        return None

    if upper_bound > 10_000:
        return "10,000+"

    return pretty_format_number(lower_bound) + "-" + pretty_format_number(upper_bound)
