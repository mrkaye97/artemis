import re
from abc import ABC, abstractmethod
from enum import Enum
from html import unescape
from typing import Any, Type, TypeVar, cast

import aiohttp
import aiohttp.client_exceptions
from nltk import word_tokenize  # type: ignore

from artemis.common.asyncio import with_retry
from artemis.common.core import dig
from artemis.crud.companies import get_company_by_ats_api_url, update_company
from artemis.db.database import SessionManager
from artemis.db.models import ATS as DBATS
from artemis.types.internal.crud.companies import CompanyUpdate
from artemis.types.internal.posting_parsing import (
    EmploymentType,
    JobPosting,
    Salary,
    WorkEnvironment,
    YearsOfExperience,
)

T = TypeVar("T")


class ATS(ABC):
    EXAMPLE_COMPANY_NAME = "Dunder Mifflin"
    EXAMPLE_JOB_TITLE = "Software Engineer"
    EXAMPLE_JOB_DESCRIPTION = "Lorem ipsum dolor sit amet"
    EXAMPLE_JOB_LOCATION__CITY = "New York City"
    EXAMPLE_JOB_LOCATION__COUNTRY = "USA"
    EXAMPLE_JOB_LOCATION__STATE = "NY"
    EXAMPLE_JOB_LOCATION__REMOTE = False
    EXAMPLE_JOB_LOCATION__HYBRID = False
    EXAMPLE_JOB_LOCATION__ONSITE = True
    EXAMPLE_JOB_EMPLOYMENT_TYPE = "fulltime"
    EXAMPLE_JOB_SALARY__MINIMUM = 100000
    EXAMPLE_JOB_SALARY__MAXIMUM = 150000
    EXAMPLE_JOB_POSTING_URL = "https://example.com/jobs/example"

    @classmethod
    @abstractmethod
    def get_api_url_constructor(cls) -> str:
        """Subclasses must define this as a class-level attribute"""
        pass

    @classmethod
    @abstractmethod
    def get_board_token_extraction_regex(cls) -> str:
        """Subclasses must define this as a class-level attribute"""
        pass

    ## NOTE: Keep implemented ATS systems (subclasses of this ABC)
    ## in sync with the AvailableATSSystems enum defined at the bottom
    ## of this module.
    def __init__(self, api_url: str):
        self.api_url = api_url

    @property
    def name(self) -> str:
        return self.__class__.__name__

    @property
    @abstractmethod
    def ats(self) -> DBATS:
        raise NotImplementedError(
            "This method needs to be implemented in the subclass."
        )

    @property
    @abstractmethod
    def example_api_response(self) -> dict[Any, Any]:
        raise NotImplementedError(
            "This method needs to be implemented in the subclass."
        )

    @staticmethod
    @abstractmethod
    def infer_ats_api_url(board_url: str) -> str:
        raise NotImplementedError(
            "This method needs to be implemented in the subclass."
        )

    @abstractmethod
    async def fetch(self) -> list[Any] | None:
        raise NotImplementedError(
            "This method needs to be implemented in the subclass."
        )

    def create_board_url_from_ats_api_url(self, api_url: str) -> str | None:
        raise NotImplementedError(
            "This method needs to be implemented in the subclass."
        )

    @abstractmethod
    def parse_ats_response(self, posting: dict[str, Any]) -> JobPosting | None:
        raise NotImplementedError(
            "This method needs to be implemented in the subclass."
        )

    def board_url_matches_this_ats(self, board_url: str) -> bool:
        return bool(re.search(self.get_board_token_extraction_regex(), board_url))

    async def collect_postings(self) -> list[JobPosting] | None:
        """Returns None if the job board could not be read, as opposed to being empty"""
        unparsed_job_postings = await self.fetch()

        if unparsed_job_postings is None:
            return None

        parsed_job_postings = [
            self.parse_ats_response(posting) for posting in unparsed_job_postings
        ]

        return [posting for posting in parsed_job_postings if posting]

    @with_retry(max_retries=5, backoff=5, max_delay=120, fallback_return_value=None)
    async def perform_fetch(self, url: str, params: dict[str, Any] = {}) -> Any:
        async with aiohttp.ClientSession() as session:
            response = await session.get(
                url,
                params=params,
                timeout=aiohttp.ClientTimeout(total=60),
            )

            if response.status == 404:
                async with SessionManager() as db:
                    db_company = await get_company_by_ats_api_url(db, ats_api_url=url)

                    if db_company:
                        await update_company(
                            db,
                            company_id=db_company.id,
                            updates=CompanyUpdate(ats_is_incorrect=True),
                        )

                return None

            response.raise_for_status()

            return await response.json()


def infer_ats_from_board_url(board_url: str) -> Type[ATS] | None:
    for ats in AvailableATSSystems:
        faux_ats_instance = ats.value(api_url="")

        if faux_ats_instance.board_url_matches_this_ats(board_url=board_url):
            return cast(Type[ATS], ats.value)

    return None


def infer_ats_from_name(ats_name: str) -> Type[ATS] | None:
    for ats in AvailableATSSystems:
        faux_ats_instance = ats.value(api_url="")
        if faux_ats_instance.name.lower() == ats_name.lower():
            return cast(Type[ATS], ats.value)

    return None


#######################################################################
#                          ATS Implementations                        #
#######################################################################
class Ashby(ATS):
    ## Documentation: https://developers.ashbyhq.com/docs/public-job-posting-api

    def __init__(self, api_url: str):
        super().__init__(api_url=api_url)

    @classmethod
    def get_api_url_constructor(cls) -> str:
        return "https://api.ashbyhq.com/posting-api/job-board/{}"

    @classmethod
    def get_board_token_extraction_regex(cls) -> str:
        return r"jobs.ashbyhq.com/([^\?]+)"

    @property
    def example_api_response(self) -> dict[str, Any]:
        ## From: https://developers.ashbyhq.com/docs/public-job-posting-api
        return {
            "title": self.EXAMPLE_JOB_TITLE,
            "location": f"{self.EXAMPLE_JOB_LOCATION__CITY}, {self.EXAMPLE_JOB_LOCATION__STATE}",
            "secondaryLocations": [
                {
                    "location": self.EXAMPLE_JOB_LOCATION__CITY,
                    "address": {
                        "addressLocality": self.EXAMPLE_JOB_LOCATION__CITY,
                        "addressRegion": self.EXAMPLE_JOB_LOCATION__STATE,
                        "addressCountry": self.EXAMPLE_JOB_LOCATION__COUNTRY,
                    },
                }
            ],
            "isListed": True,
            "isRemote": self.EXAMPLE_JOB_LOCATION__REMOTE,
            "descriptionHtml": f"<div>{self.EXAMPLE_JOB_DESCRIPTION}</div>",
            "descriptionPlain": self.EXAMPLE_JOB_DESCRIPTION,
            "publishedAt": "2021-04-30T16:21:55.393+00:00",
            "employmentType": self.EXAMPLE_JOB_EMPLOYMENT_TYPE,
            "address": {
                "postalAddress": {
                    "addressLocality": self.EXAMPLE_JOB_LOCATION__CITY,
                    "addressRegion": None,
                    "addressCountry": self.EXAMPLE_JOB_LOCATION__COUNTRY,
                }
            },
            "jobUrl": self.EXAMPLE_JOB_POSTING_URL,
            "applyUrl": "https://jobs.ashbyhq.com/example/apply",
        }

    @staticmethod
    def infer_ats_api_url(board_url: str) -> str:
        board_token = re.findall(Ashby.get_board_token_extraction_regex(), board_url)

        if not board_token:
            return ""

        board_token = board_token[0]
        return Ashby.get_api_url_constructor().format(board_token)

    @property
    def ats(self) -> DBATS:
        return DBATS.ASHBY

    def create_board_url_from_ats_api_url(self, api_url: str) -> str | None:
        match = re.search(r"api\.ashbyhq\.com/posting-api/job-board/([^/]+)", api_url)
        if match:
            board_token = match.group(1)
            return f"https://jobs.ashbyhq.com/{board_token}"
        else:
            return None

    async def fetch(self) -> list[dict[str, Any]] | None:
        json = await self.perform_fetch(
            self.api_url, params={"includeCompensation": "true"}
        )

        if not json:
            return None

        postings: list[dict[str, Any]] | None = json.get("jobs")

        if postings is None:
            return None

        return [p for p in postings if p.get("isListed")]

    def parse_ats_response(self, posting: dict[str, Any]) -> JobPosting | None:
        if not posting.get("title") or not posting.get("jobUrl"):
            return None

        city = (
            ", ".join(
                filter(
                    lambda x: bool(x),
                    [
                        dig(posting, "address", "postalAddress", "addressLocality"),
                        dig(posting, "address", "postalAddress", "addressRegion"),
                    ],
                )
            )
            or None
        )

        scrapeable_salary = dig(
            posting,
            "compensation",
            "scrapeableCompensationSalarySummary",
        )

        if scrapeable_salary:
            salary_components = scrapeable_salary.split(" - ")

            try:
                salary__low = int(
                    float(re.sub("[^0-9.]", "", salary_components[0])) * 1000
                )
            except Exception:
                salary__low = None

            try:
                salary__high = int(
                    float(re.sub("[^0-9.]", "", salary_components[1])) * 1000
                )
            except Exception:
                salary__high = None

            salary = Salary(minimum=salary__low, maximum=salary__high)
        else:
            salary = Salary()

        is_remote = bool(posting.get("isRemote", ""))

        return JobPosting(
            text=posting["title"],
            href=posting["jobUrl"],
            city=city,
            country=dig(posting, "address", "postalAddress", "addressCountry"),
            salary=salary,
            employment_type=EmploymentType(
                employment_type=posting.get("employmentType")
            ),
            work_environment=WorkEnvironment(
                work_environment="remote" if is_remote else None
            ),
            years_of_experience=YearsOfExperience(),
            content__html=posting.get("descriptionHtml"),
        )


class Greenhouse(ATS):
    ## Documentation: https://developers.greenhouse.io/job-board.html#list-jobs

    def __init__(self, api_url: str):
        super().__init__(api_url=api_url)

    @classmethod
    def get_api_url_constructor(cls) -> str:
        return "https://boards-api.greenhouse.io/v1/boards/{}/jobs"

    @classmethod
    def get_board_token_extraction_regex(cls) -> str:
        return r"boards.greenhouse.io/([^/]+)"

    @property
    def example_api_response(self) -> dict[Any, Any]:
        ## From: https://developers.greenhouse.io/job-board.html#list-jobs
        return {
            "id": 127817,
            "internal_job_id": 144381,
            "title": self.EXAMPLE_JOB_TITLE,
            "updated_at": "2016-01-14T10:55:28-05:00",
            "requisition_id": "50",
            "location": {"name": self.EXAMPLE_JOB_LOCATION__CITY},
            "absolute_url": self.EXAMPLE_JOB_POSTING_URL,
            "metadata": None,
            "content": f"<p>{self.EXAMPLE_JOB_DESCRIPTION}</p>",
            "offices": [
                {
                    "id": 8304,
                    "name": "East Coast",
                    "location": self.EXAMPLE_JOB_LOCATION__COUNTRY,
                    "parent_id": None,
                    "child_ids": [8787],
                },
                {
                    "id": 8787,
                    "name": self.EXAMPLE_JOB_LOCATION__CITY,
                    "location": f"{self.EXAMPLE_JOB_LOCATION__CITY}, {self.EXAMPLE_JOB_LOCATION__STATE}, {self.EXAMPLE_JOB_LOCATION__COUNTRY}",
                    "parent_id": 8304,
                    "child_ids": [],
                },
            ],
        }

    @property
    def ats(self) -> DBATS:
        return DBATS.GREENHOUSE

    @staticmethod
    def infer_ats_api_url(board_url: str) -> str:
        board_token = re.findall(
            Greenhouse.get_board_token_extraction_regex(), board_url
        )

        if not board_token or board_token[0] == "embed":
            board_token = re.findall(r"for=([^&]+)", board_url)

        if not board_token:
            return ""

        board_token = board_token[0]
        return Greenhouse.get_api_url_constructor().format(board_token)

    def create_board_url_from_ats_api_url(self, api_url: str) -> str | None:
        match = re.search(r"boards-api\.greenhouse\.io/v1/boards/([^/]+)/jobs", api_url)
        if match:
            board_token = match.group(1)
            return f"https://boards.greenhouse.io/{board_token}"
        else:
            return None

    async def fetch(self) -> list[dict[str, Any]] | None:
        json = await self.perform_fetch(self.api_url, params={"content": "true"})

        if not json:
            return None

        return cast(list[dict[str, Any]] | None, json.get("jobs"))

    def parse_ats_response(self, posting: dict[str, Any]) -> JobPosting | None:
        if not posting.get("title") or not posting.get("absolute_url"):
            return None

        posting_location = (dig(posting, "location", "name") or "").lower()
        is_remote = (
            posting_location == "remote"
            or "remote" in word_tokenize(posting_location)
            or "remote" in word_tokenize(str(posting["title"]).lower())
        )

        return JobPosting(
            text=str(posting["title"]),
            href=str(posting["absolute_url"]),
            city=dig(posting, "location", "name"),
            content__html=unescape(posting.get("content", "")),
            work_environment=WorkEnvironment(
                work_environment="remote" if is_remote else None
            ),
            employment_type=EmploymentType(),
            salary=Salary(),
            years_of_experience=YearsOfExperience(),
        )


class Lever(ATS):
    ## Documentation: https://hire.lever.co/developer/documentation#list-all-postings

    def __init__(self, api_url: str):
        super().__init__(api_url=api_url)

    @classmethod
    def get_api_url_constructor(cls) -> str:
        return "https://api.lever.co/v0/postings/{}"

    @classmethod
    def get_board_token_extraction_regex(cls) -> str:
        return r"jobs.lever.co/([^/]+)"

    @property
    def example_api_response(self) -> dict[Any, Any]:
        ## From: https://hire.lever.co/developer/documentation#list-all-postings
        return {
            "id": "f2f01e16-27f8-4711-a728-7d49499795a0",
            "text": self.EXAMPLE_JOB_TITLE,
            "createdAt": 1407779365624,
            "updatedAt": 1407779365624,
            "user": "ec1cb1bb-8b58-4834-bc6e-b2af06296e4a",
            "owner": "ec1cb1bb-8b58-4834-bc6e-b2af06296e4a",
            "hiringManager": "ec1cb1bb-8b58-4834-bc6e-b2af06296e4a",
            "confidentiality": "non-confidential",
            "categories": {
                "team": "Platform",
                "location": self.EXAMPLE_JOB_LOCATION__CITY,
                "allLocations": ["San Francisco", self.EXAMPLE_JOB_LOCATION__CITY],
                "commitment": self.EXAMPLE_JOB_EMPLOYMENT_TYPE,
                "level": "Senior",
            },
            "descriptionPlain": self.EXAMPLE_JOB_DESCRIPTION,
            "description": "<div>" + self.EXAMPLE_JOB_DESCRIPTION + "</div>",
            "lists": [
                {
                    "text": "Job requirements",
                    "content": "<li>Quick learner</li><li>Ambitious</li>",
                }
            ],
            "closing": "Our company is proud to be an equal opportunity workplace.",
            "closingHtml": '<div>Our <a href="https://www.lever.co/" class="postings-link">company</a> is <span style="font-size: 18px;">proud</span> to be an equal opportunity workplace.</div>',
            "tags": [],
            "state": "published",
            "distributionChannels": ["internal", "public"],
            "reqCode": "7381912",
            "requisitionCodes": ["7381912"],
            "hostedUrl": self.EXAMPLE_JOB_POSTING_URL,
            "urls": {
                "list": "https://jobs.lever.co/example",
                "show": "https://jobs.lever.co/example/f2f01e16-27f8-4711-a728-7d49499795a0/",
                "apply": "https://jobs.lever.co/example/f2f01e16-27f8-4711-a728-7d49499795a0/apply",
            },
            "workplaceType": "remote"
            if self.EXAMPLE_JOB_LOCATION__REMOTE
            else "onsite",
        }

    @property
    def ats(self) -> DBATS:
        return DBATS.LEVER

    @staticmethod
    def infer_ats_api_url(board_url: str) -> str:
        board_token = re.findall(Lever.get_board_token_extraction_regex(), board_url)

        if not board_token:
            return ""

        board_token = board_token[0]
        return Lever.get_api_url_constructor().format(board_token)

    def create_board_url_from_ats_api_url(self, api_url: str) -> str | None:
        match = re.search(r"api\.lever\.co/v0/postings/([^/]+)", api_url)
        if match:
            board_token = match.group(1)
            return f"https://jobs.lever.co/{board_token}"
        else:
            return None

    async def fetch(self) -> list[dict[str, Any]] | None:
        return cast(list[dict[str, Any]] | None, await self.perform_fetch(self.api_url))

    def parse_ats_response(self, posting: dict[str, Any]) -> JobPosting | None:
        if not posting.get("text") or not posting.get("hostedUrl"):
            return None

        html_description = posting.get("description")
        html_additional = posting.get("additional")
        html_lists = "".join(
            [
                "<h1>" + lst.get("text", "") + "</h1>" + lst.get("content")
                for lst in posting.get("lists", [])
            ]
        )

        content__html = (
            "".join([x for x in [html_description, html_additional, html_lists] if x])
            or None
        )

        return JobPosting(
            text=posting["text"],
            href=posting["hostedUrl"],
            city=dig(posting, "categories", "location"),
            country=posting.get("country"),
            content__html=content__html,
            work_environment=WorkEnvironment(
                work_environment=posting.get("workplaceType")
            ),
            employment_type=EmploymentType(
                employment_type=dig(posting, "categories", "commitment")
            ),
            salary=Salary(
                minimum=dig(posting, "salaryRange", "min"),
                maximum=dig(posting, "salaryRange", "max"),
            ),
            years_of_experience=YearsOfExperience(),
        )


class AvailableATSSystems(Enum):
    ASHBY = Ashby
    GREENHOUSE = Greenhouse
    LEVER = Lever
