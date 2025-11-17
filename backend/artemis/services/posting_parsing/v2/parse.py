import json
import re
from typing import Literal

import instructor
from bs4 import BeautifulSoup
from nltk import word_tokenize  # type: ignore
from openai import AsyncOpenAI
from pydantic import field_validator

from artemis.config import settings
from artemis.telemetry.logging.logger import logger
from artemis.types.internal.posting_parsing import JobPosting
from artemis.types.shared import BaseModel

client = instructor.patch(AsyncOpenAI(api_key=settings.openai_api_key))


class SalaryRange(BaseModel):
    minimum: int | None
    maximum: int | None


class PostingMetadata(BaseModel):
    years_of_experience: int | None
    salary_range: SalaryRange | None
    location: str | None
    work_environment: Literal["remote", "hybrid", "on site"] | None
    employment_type: Literal[
        "fulltime",
        "parttime",
        "contract",
        "freelance or project",
        "internship",
        "other",
    ] | None

    @field_validator("employment_type", mode="before")
    @classmethod
    def _parse_raw_employment_type(
        cls, v: str
    ) -> (
        Literal[
            "fulltime",
            "parttime",
            "contract",
            "freelance or project",
            "internship",
            "other",
        ]
        | None
    ):
        if not v:
            return None

        employment_type = re.sub("[^a-z]", "", v.lower())

        if "fulltime" in employment_type:
            return "fulltime"
        if "permanent" in employment_type:
            return "fulltime"
        if "parttime" in employment_type:
            return "parttime"
        if "intern" in employment_type:
            return "internship"
        if "contract" in employment_type:
            return "contract"
        if "freelance" in employment_type:
            return "contract"

        return None

    @field_validator("work_environment", mode="before")
    @classmethod
    def _parse_raw_work_environment(
        cls, v: str
    ) -> Literal["remote", "hybrid", "on site"] | None:
        if not v:
            return None

        cleaned = re.sub(r"[,\-/\s\t\n:;]", " ", v.lower())
        words = word_tokenize(cleaned)

        if "remote" in words:
            return "remote"

        if "anywhere" in words:
            return "remote"

        match v.lower():
            case "onsite":
                return "on site"
            case "on_site":
                return "on site"
            case "on-site":
                return "on site"
            case "on site":
                return "on site"
            case "remote":
                return "remote"
            case "hybrid":
                return "hybrid"
            case "up to 100% work from home":
                return "remote"
            case "up to 90% work from home":
                return "hybrid"
            case "up to 80% work from home":
                return "hybrid"
            case "up to 70% work from home":
                return "hybrid"
            case "up to 60% work from home":
                return "hybrid"
            case "up to 50% work from home":
                return "hybrid"
            case "up to 40% work from home":
                return "hybrid"
            case "up to 30% work from home":
                return "hybrid"
            case "up to 20% work from home":
                return "hybrid"
            case "up to 10% work from home":
                return "hybrid"
            case _:
                return None


SYSTEM_PROMPT = """
    You're a job posting parser. You're given the content a job posting (in addition to some metadata that comes directly from the ATS) and asked to extract
    metadata from it into a structured format. The pieces of metadata you need to extract are:
    1. The years of experience required for the role. Note that this should be the minimum number of years of experience required,
        but if a role specifies e.g. "2+ years working in React, 5+ years of engineering experience", you would return 5. But if the posting only specifies (e.g.) "2-4 years of experience", you would return 2.
    2. The salary range for the role. If the role specifies multiple possible salaries, for example different bands per location,
        you should return the widest range. For example, if the role specifies a salary of $100,000 - $150,000 in New York and $90,000 - $140,000 in San Francisco,
        you should return $90,000 - $150,000.
    3. The location of the role. You must adhere to the following format: "New York, New York, United States" if the role is in the US (city, state, country format),
        or e.g. "Accra, Ghana" if the role is outside the US (city, country). If the role specifies multiple locations, you should return the first one. For example, if the posting says "Boston", you should interpret that as "Boston, Massachusetts, United States". In addition, use your best judgement to infer the location. You must return a valid location, so "San Francisco, Massachusetts, United States" would be incorrect.
    4. The work environment of the role, i.e. if it's remote, hybrid, or on site.
    5. The employment type of the role, i.e. full-time, part-time, contract, etc.

    If, for any of these pieces of metadata, you can't find a value in the posting, you should return null for that field. In addition, note that we only want to parse
    REQUIREMENTS. For instance, if a role says "We offer a relocation bonus for employees willing to move to New York", that does not necessarily mean the role is in New York.
"""


async def parse_posting(posting: JobPosting) -> PostingMetadata | None:
    soup = BeautifulSoup(posting.content__html or "", "html.parser")

    posting_content = {
        "content": soup.get_text("\n"),
        "salary": posting.salary.model_dump(),
        "work_environment": posting.work_environment.model_dump(),
        "employment_type": posting.employment_type.model_dump(),
        "years_of_experience": posting.years_of_experience.model_dump(),
        "city": posting.city,
        "country": posting.country,
    }

    try:
        completion = await client.chat.completions.create(
            model="gpt-5-nano",
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "PostingMetadata",
                    "schema": PostingMetadata.model_json_schema(),
                },
            },
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": json.dumps(posting_content)},
            ],
        )

        content = completion.choices[0].message.content

        if not content:
            return None

        return PostingMetadata.model_validate_json(content)
    except Exception:
        logger.exception("Failed to parse posting metadata")
        return None
