from typing import cast
from uuid import UUID

from pydantic import Field, field_validator

from artemis.db.models import ApplicationStatus, PreferenceFavoriteIgnore
from artemis.types.internal.crud.users import User
from artemis.types.shared import BaseModel


class JobTitle(BaseModel):
    id: UUID
    name: str
    job_field_id: UUID


class JobField(BaseModel):
    id: UUID
    name: str


class Application(BaseModel):
    posting_id: UUID
    status: ApplicationStatus


class CityWithLatLongCoords(BaseModel):
    city_id: UUID
    lat: float
    lon: float


class Location(BaseModel):
    country_id: UUID
    geo_subdivision_id: UUID | None
    city_lat_long_coords: CityWithLatLongCoords | None


class WorkEnvironment(BaseModel):
    id: UUID
    name: str


class YearsOfExperience(BaseModel):
    id: UUID
    name: str
    lower_bound: int
    upper_bound: int


class EmploymentType(BaseModel):
    id: UUID
    name: str


class JobTitleSynonym(BaseModel):
    id: UUID
    name: str
    job_title_id: UUID


class City(BaseModel):
    id: UUID
    geo_subdivision_name: str | None
    country_name: str | None
    name: str

    latitude: float | None
    longitude: float | None

    country_id: UUID | None
    geo_subdivision_id: UUID | None

    country_iso2: str | None


class Country(BaseModel):
    id: UUID
    name: str
    iso2: str = Field(max_length=2)
    iso3: str = Field(max_length=3)


class GeoSubdivision(BaseModel):
    id: UUID
    name: str
    country_id: UUID


class UserPreferencesSchema(BaseModel):
    user_id: UUID

    boost_words: list[str] = Field(default_factory=list)
    penalize_words: list[str] = Field(default_factory=list)
    country_id: UUID
    location: list[Location] = Field(default_factory=list)
    title_synonyms: list[UUID] = Field(default_factory=list)
    employment_types: list[UUID] = Field(default_factory=list)
    work_environments: list[UUID] = Field(default_factory=list)
    favorite_companies: list[UUID] = Field(default_factory=list)
    excluded_companies: list[UUID] = Field(default_factory=list)
    minimum_salary: int | None = None
    minimum_years_of_experience: int
    maximum_years_of_experience: int
    wants_remote: bool

    applications: list[Application]

    @field_validator("location", mode="before")
    @classmethod
    def validate_location(cls, value: list[dict[str, UUID | float]]) -> list[Location]:
        return [
            Location(
                country_id=location["country_id"],
                geo_subdivision_id=location["geo_subdivision_id"],
                city_lat_long_coords=CityWithLatLongCoords(
                    city_id=location["city_id"],
                    lat=location["latitude"],
                    lon=location["longitude"],
                )
                if location.get("latitude") and location.get("longitude")
                else None,
            )
            for location in value
        ]

    @field_validator("applications", mode="before")
    @classmethod
    def validate_applications(
        cls, value: list[dict[str, UUID | str]]
    ) -> list[Application]:
        return [
            Application(
                posting_id=application["posting_id"],
                status=ApplicationStatus[cast(str, application["status"])],
            )
            for application in value
        ]


class BasePreference(BaseModel):
    user_id: UUID


class KeywordPreference(BasePreference):
    user_id: UUID
    keyword: str
    status: PreferenceFavoriteIgnore


class CompanyPreference(BasePreference):
    company_name: str
    company_id: UUID
    status: PreferenceFavoriteIgnore
    favicon_external_key: str | None = None


class EmploymentTypePreference(BasePreference):
    employment_type_name: str
    employment_type_id: UUID


class WorkEnvironmentPreference(BasePreference):
    work_environment_name: str
    work_environment_id: UUID


class JobTitlePreference(BasePreference):
    job_title_name: str
    job_title_id: UUID


class CountryPreference(BasePreference):
    country_id: UUID


class GeoSubdivisionPreference(BasePreference):
    geo_subdivision_id: UUID


class CityPreference(BasePreference):
    city_id: UUID


class AllPreferences(BaseModel):
    user: User
    keywords: list[KeywordPreference]
    companies: list[CompanyPreference]
    employment_types: list[EmploymentTypePreference]
    job_titles: list[JobTitlePreference]
    work_environments: list[WorkEnvironmentPreference]
    countries: list[CountryPreference]
    subdivisions: list[GeoSubdivisionPreference]
    cities: list[CityPreference]

    all_employment_types: list[EmploymentType]
    all_job_titles: list[JobTitle]
    all_job_fields: list[JobField]
    all_work_environments: list[WorkEnvironment]
    all_countries: list[Country]
