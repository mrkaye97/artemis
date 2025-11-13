from collections import Counter
from unittest import mock

import pytest

from artemis.services.ats import (
    Ashby,
    AvailableATSSystems,
    Greenhouse,
    GreenhouseEU,
    Lever,
    LeverEU,
    Pinpoint,
    SmartRecruiters,
    Workable,
)
from artemis.types.internal.posting_parsing import JobPosting, Salary


@pytest.mark.parametrize(
    "ats", [ats for ats in AvailableATSSystems if ats.name != "GOOGLE"]
)
@pytest.mark.asyncio()
async def test_creating_job_postings_from_ats_response(
    ats: AvailableATSSystems,
) -> None:
    ats_instance = ats.value("https://foo.com/jobs")
    with mock.patch.object(
        type(ats_instance),
        "fetch",
        return_value=[ats_instance.example_api_response],
    ):
        result = await ats_instance.collect_postings()

        assert isinstance(result, list)

        posting = result[0]

        assert isinstance(posting, JobPosting)

        assert posting.text == ats_instance.EXAMPLE_JOB_TITLE


@pytest.mark.asyncio()
async def test_greenhouse() -> None:
    greenhouse = Greenhouse("https://example.com")
    with mock.patch.object(
        Greenhouse,
        "fetch",
        return_value=[greenhouse.example_api_response],
    ):
        posting = (await greenhouse.collect_postings())[0]

        assert posting.city == greenhouse.EXAMPLE_JOB_LOCATION__CITY
        assert posting.text == greenhouse.EXAMPLE_JOB_TITLE
        assert posting.href == greenhouse.EXAMPLE_JOB_POSTING_URL


@pytest.mark.asyncio()
async def test_greenhouse_eu() -> None:
    greenhouse = GreenhouseEU("https://example.com")
    with mock.patch.object(
        GreenhouseEU,
        "fetch",
        return_value=[greenhouse.example_api_response],
    ):
        posting = (await greenhouse.collect_postings())[0]

        assert posting.city == greenhouse.EXAMPLE_JOB_LOCATION__CITY
        assert posting.text == greenhouse.EXAMPLE_JOB_TITLE
        assert posting.href == greenhouse.EXAMPLE_JOB_POSTING_URL


@pytest.mark.asyncio()
async def test_lever() -> None:
    lever = Lever("https://example.com")
    with mock.patch.object(
        Lever,
        "fetch",
        return_value=[lever.example_api_response],
    ):
        posting = (await lever.collect_postings())[0]

        assert posting.city == lever.EXAMPLE_JOB_LOCATION__CITY
        assert posting.text == lever.EXAMPLE_JOB_TITLE
        assert posting.href == lever.EXAMPLE_JOB_POSTING_URL
        assert "<div>" + lever.EXAMPLE_JOB_DESCRIPTION + "</div>" in (
            posting.content__html or ""
        )
        assert "<h1>" in (posting.content__html or "")


@pytest.mark.asyncio()
async def test_lever_eu() -> None:
    lever = LeverEU("https://example.com")
    with mock.patch.object(
        LeverEU,
        "fetch",
        return_value=[lever.example_api_response],
    ):
        posting = (await lever.collect_postings())[0]

        assert posting.city == lever.EXAMPLE_JOB_LOCATION__CITY
        assert posting.text == lever.EXAMPLE_JOB_TITLE
        assert posting.href == lever.EXAMPLE_JOB_POSTING_URL
        assert "<div>" + lever.EXAMPLE_JOB_DESCRIPTION + "</div>" in (
            posting.content__html or ""
        )
        assert "<h1>" in (posting.content__html or "")


@pytest.mark.asyncio()
async def test_smartrecruiters() -> None:
    smartrecruiters = SmartRecruiters("https://example.com")
    with mock.patch.object(
        SmartRecruiters,
        "fetch",
        return_value=[smartrecruiters.example_api_response],
    ):
        posting = (await smartrecruiters.collect_postings())[0]

        assert posting.city == smartrecruiters.EXAMPLE_JOB_LOCATION__CITY
        assert posting.country == smartrecruiters.EXAMPLE_JOB_LOCATION__COUNTRY

        assert posting.text == smartrecruiters.EXAMPLE_JOB_TITLE
        assert posting.href == smartrecruiters.EXAMPLE_JOB_POSTING_URL

        assert (
            posting.employment_type.employment_type
            == smartrecruiters.EXAMPLE_JOB_EMPLOYMENT_TYPE
        )


@pytest.mark.asyncio()
async def test_workable() -> None:
    workable = Workable("https://example.com")
    with mock.patch.object(
        Workable,
        "fetch",
        return_value=[workable.example_api_response],
    ):
        posting = (await workable.collect_postings())[0]

        assert posting.city == workable.EXAMPLE_JOB_LOCATION__CITY
        assert posting.country == workable.EXAMPLE_JOB_LOCATION__COUNTRY

        assert posting.text == workable.EXAMPLE_JOB_TITLE
        assert posting.href == workable.EXAMPLE_JOB_POSTING_URL

        assert (
            posting.employment_type.employment_type
            == workable.EXAMPLE_JOB_EMPLOYMENT_TYPE
        )


@pytest.mark.asyncio()
async def test_ashby() -> None:
    ashby = Ashby("https://example.com")
    with mock.patch.object(
        Ashby,
        "fetch",
        return_value=[ashby.example_api_response],
    ):
        posting = (await ashby.collect_postings())[0]

        assert posting.city == ashby.EXAMPLE_JOB_LOCATION__CITY
        assert posting.country == ashby.EXAMPLE_JOB_LOCATION__COUNTRY

        assert posting.text == ashby.EXAMPLE_JOB_TITLE
        assert posting.href == ashby.EXAMPLE_JOB_POSTING_URL

        assert (
            posting.employment_type.employment_type == ashby.EXAMPLE_JOB_EMPLOYMENT_TYPE
        )

        assert ashby.EXAMPLE_JOB_DESCRIPTION in (posting.content__html or "")


@pytest.mark.asyncio()
async def test_pinpoint() -> None:
    pinpoint = Pinpoint("https://example.com")

    with mock.patch.object(
        Pinpoint,
        "fetch",
        return_value=[pinpoint.example_api_response],
    ):
        posting = (await pinpoint.collect_postings())[0]

        assert posting.city == pinpoint.EXAMPLE_JOB_LOCATION__CITY

        assert posting.text == pinpoint.EXAMPLE_JOB_TITLE
        assert posting.href == pinpoint.EXAMPLE_JOB_POSTING_URL

        assert pinpoint.EXAMPLE_JOB_DESCRIPTION in (posting.content__html or "")

        assert posting.salary == Salary(
            minimum=pinpoint.EXAMPLE_JOB_SALARY__MINIMUM,
            maximum=pinpoint.EXAMPLE_JOB_SALARY__MAXIMUM,
        )


@pytest.mark.asyncio()
async def test_unique_ats_metadata() -> None:
    names: Counter[str] = Counter()
    api_url_constructors: Counter[str] = Counter()
    board_token_extraction_regexes: Counter[str] = Counter()

    for ats in AvailableATSSystems:
        ## Greenhouse EU is a duplicate of Greenhouse
        if ats.name in ["GREENHOUSE__EU", "LEVER__EU"]:
            continue

        ats_instance = ats.value("https://foo.com/jobs")

        names[ats_instance.name] += 1
        api_url_constructors[ats_instance.get_api_url_constructor()] += 1
        board_token_extraction_regexes[
            ats_instance.get_board_token_extraction_regex()
        ] += 1

    assert not [name for name, count in names.items() if count > 1]
    assert not [
        api_url_constructor
        for api_url_constructor, count in api_url_constructors.items()
        if count > 1
    ]
    assert not [
        board_token_extraction_regex
        for board_token_extraction_regex, count in board_token_extraction_regexes.items()
        if count > 1
    ]
