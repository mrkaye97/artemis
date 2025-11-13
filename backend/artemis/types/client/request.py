from enum import Enum
from typing import Literal
from uuid import UUID

from artemis.db.models import ApplicationStatus, PreferenceFavoriteIgnore
from artemis.types.internal.crud.postings import (
    PostingMatchStatus as PostingMatchStatus,
)
from artemis.types.internal.crud.postings import PostingSortOrder
from artemis.types.internal.crud.users import UserUpdate
from artemis.types.shared import BaseModel


class UserPatch(UserUpdate):
    pass


class ApplicationPost(BaseModel):
    posting_id: UUID
    status: ApplicationStatus


class PostingPostedAtFilterOption(str, Enum):
    all = "all"
    one_month = "one_month"
    one_week = "one_week"
    two_days = "two_days"
    one_day = "one_day"


class BasePostingRequestBody(BaseModel):
    since: PostingPostedAtFilterOption
    limit: int
    skip: int


class MatchedPostingsPost(BasePostingRequestBody):
    query_type: Literal["matched"]
    include: PostingMatchStatus = PostingMatchStatus.ALL
    sort_by: PostingSortOrder = PostingSortOrder.BEST_MATCH


class SingleCompanyPostingsPost(BasePostingRequestBody):
    query_type: Literal["single_company"]
    company_id: UUID


class KeywordPreferencePost(BaseModel):
    keyword: str
    status: PreferenceFavoriteIgnore


class CompanyPreferencePost(BaseModel):
    company_id: UUID
    status: PreferenceFavoriteIgnore


class EmploymentTypePreferencePost(BaseModel):
    employment_type_id: UUID


class JobTitlePreferencePost(BaseModel):
    job_title_id: UUID


class JobFieldPreferencePost(BaseModel):
    job_field_id: UUID


class WorkEnvironmentPreferencePost(BaseModel):
    work_environment_id: UUID


class CityPreferencePost(BaseModel):
    city_id: UUID


class CountryPreferencePost(BaseModel):
    country_id: UUID


class GeoSubdivisionPreferencePost(BaseModel):
    geo_subdivision_id: UUID


class CityGet(BaseModel):
    country_id: UUID | None = None
    geo_subdivision_ids: list[UUID] | None = None
