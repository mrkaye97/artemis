from datetime import datetime
from enum import Enum
from uuid import UUID, uuid4

from pydantic import Field

from artemis.types.internal.crud.companies import Company
from artemis.types.shared import BaseModel


class PostingMatchStatus(str, Enum):
    SAVED = "saved"
    APPLIED = "applied"
    EXCLUDED = "excluded"
    ALL = "all"


class PostingSortOrder(Enum):
    BEST_MATCH = "best_match"
    MOST_RECENT = "most_recent"


class Posting(BaseModel):
    id: UUID
    company_id: UUID

    link_text: str
    link_href: str

    created_at: datetime
    updated_at: datetime

    city: str | None = None
    city_id: UUID | None = None

    country: str | None = None
    country_id: UUID | None = None

    geo_subdivision: str | None = None
    geo_subdivision_id: UUID | None = None

    is_remote: bool | None = None
    is_open: bool

    salary__minimum: int | None = None
    salary__maximum: int | None = None

    years_of_experience: int | None = None

    work_environment: str | None = None
    work_environment_id: UUID | None = None

    employment_type: str | None = None
    employment_type_id: UUID | None = None

    job_title_synonym_id: UUID | None = None

    content__html: str | None = None
    content__text: str | None = None

    is_saved_posting: bool | None = None
    is_applied_posting: bool | None = None
    is_ignored_posting: bool | None = None

    last_opened_at: datetime
    last_closed_at: datetime | None = None


class PostingWithCompany(Posting):
    company: Company


class PostingResponse(BaseModel):
    postings: list[PostingWithCompany]
    total: int


class PostingCreate(BaseModel):
    company_id: UUID

    link_text: str
    link_href: str

    content__html: str | None = None

    city__freetext: str | None = None
    country__freetext: str | None = None

    city_id: UUID | None = None
    country_id: UUID | None = None
    geo_subdivision_id: UUID | None = None

    is_open: bool = True

    years_of_experience: int | None = None
    work_environment_id: UUID | None = None
    job_title_synonym_id: UUID | None = None
    employment_type_id: UUID | None = None
    salary__minimum: int | None = None
    salary__maximum: int | None = None

    updated_at: datetime = Field(default_factory=datetime.now)
    created_at: datetime = Field(default_factory=datetime.now)


class PostingUpdate(BaseModel):
    company_id: UUID | None = None
    link_text: str | None = None
    link_href: str | None = None
    content__html: str | None = None
    content__text: str | None = None
    city_id: UUID | None = None
    country_id: UUID | None = None
    geo_subdivision_id: UUID | None = None
    city__freetext: str | None = None
    country__freetext: str | None = None
    years_of_experience: int | None = None
    work_environment_id: UUID | None = None
    employment_type_id: UUID | None = None
    job_title_synonym_id: UUID | None = None
    salary__minimum: int | None = None
    salary__maximum: int | None = None
    is_open: bool | None = None
    last_opened_at: datetime | None = None
    last_closed_at: datetime | None = None


class EmailablePosting(BaseModel):
    company_name: str
    favicon_url: str
    posting_title: str
    zen_posting_url: str
    posting_salary: str | None = None
    posting_location: str | None = None
    posting_work_environment: str | None = None
    posting_years_of_experience: int | None = None
