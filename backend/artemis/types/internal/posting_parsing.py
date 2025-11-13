import re
from typing import Literal, Optional
from uuid import UUID

from bs4 import BeautifulSoup
from nh3 import clean
from nltk import word_tokenize  # type: ignore
from pydantic import field_validator

from artemis.types.shared import BaseModel


class Salary(BaseModel):
    minimum: int | None = None
    maximum: int | None = None

    @field_validator("minimum", mode="before")
    @classmethod
    def _parse_minimum(cls, v: int | None = None) -> int | None:
        if not v:
            return None

        try:
            v = int(v)
        except ValueError:
            return None

        ## If the salary is less than $1,000,
        ## it's probably an hourly wage and we
        ## shouldn't include it
        if v < 1_000:
            return None

        if v > 1_000_000:
            return None

        return v

    @field_validator("maximum", mode="before")
    @classmethod
    def _parse_maximum(cls, v: int | None = None) -> int | None:
        if not v:
            return None

        try:
            v = int(v)
        except ValueError:
            return None

        ## If the salary is less than $1,000,
        ## it's probably an hourly wage and we
        ## shouldn't include it
        if v < 1_000:
            return None

        if v > 1_000_000:
            return None

        return v


class EmploymentType(BaseModel):
    employment_type: Optional[
        Literal["fulltime", "internship", "parttime", "contract"]
    ] = None

    @field_validator("employment_type", mode="before")
    @classmethod
    def _parse_raw_employment_type(
        cls, v: str
    ) -> Optional[Literal["fulltime", "internship", "parttime", "contract"]]:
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


class YearsOfExperience(BaseModel):
    years_of_experience: int | None = None


class WorkEnvironment(BaseModel):
    work_environment: Optional[Literal["remote", "hybrid", "onsite"]] = None

    @field_validator("work_environment", mode="before")
    @classmethod
    def _parse_raw_work_environment(
        cls, v: str
    ) -> Optional[Literal["remote", "hybrid", "onsite"]]:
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
                return "onsite"
            case "on_site":
                return "onsite"
            case "on-site":
                return "onsite"
            case "on site":
                return "onsite"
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


class JobPosting(BaseModel):
    text: str
    href: str

    work_environment: WorkEnvironment
    employment_type: EmploymentType
    salary: Salary
    years_of_experience: YearsOfExperience

    job_title_id: UUID | None = None

    city: str | None = None
    country: str | None = None

    content__html: str | None = None

    @field_validator("content__html")
    @classmethod
    def parse_content_html(cls, v: str) -> str | None:
        if v:
            cleaned_html = clean(v)
            soup = BeautifulSoup(cleaned_html, "html.parser")

            for tag in soup.find_all():
                if tag.name in ["img", "embed", "script", "iframe", "hr"]:
                    tag.decompose()

            return str(soup)

        return None
