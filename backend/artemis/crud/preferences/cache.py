from typing import Any, ParamSpec, TypeVar
from uuid import UUID

from sqlalchemy import (
    Float,
    Integer,
    Select,
    String,
    cast,
    exists,
    func,
    literal,
    select,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSON
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.db.models import (
    Application,
    City,
    CityPreference,
    CompanyPreference,
    CountryPreference,
    EmploymentTypePreference,
    GeoSubdivision,
    GeoSubdivisionPreference,
    JobTitlePreference,
    KeywordPreference,
    PreferenceFavoriteIgnore,
    User,
    WorkEnvironment,
    WorkEnvironmentPreference,
)
from artemis.types.internal.crud.preferences import UserPreferencesSchema

P = ParamSpec("P")
R = TypeVar("R")


def build_user_preferences_query(user_id: UUID | None) -> Select[Any]:
    city_preferences = (
        select(
            CityPreference.user_id,
            CityPreference.city_id,
            City.longitude,
            City.latitude,
            City.geo_subdivision_id,
            GeoSubdivision.country_id,
        )
        .select_from(CityPreference)
        .join(City)
        .join(GeoSubdivision)
        .filter(CityPreference.user_id == user_id)
        .cte(name="city_prefs")
    )

    geos_without_cities = (
        select(
            GeoSubdivisionPreference.user_id,
            cast(literal(None), Integer).label("city_id"),
            cast(literal(None), Float).label("longitude"),
            cast(literal(None), Float).label("latitude"),
            GeoSubdivisionPreference.geo_subdivision_id,
            GeoSubdivision.country_id,
        )
        .select_from(GeoSubdivisionPreference)
        .join(GeoSubdivision)
        .filter(
            GeoSubdivisionPreference.user_id == user_id,
            ~exists(
                select(1)
                .select_from(city_preferences)
                .where(
                    city_preferences.c.user_id == GeoSubdivisionPreference.user_id,
                    city_preferences.c.geo_subdivision_id
                    == GeoSubdivisionPreference.geo_subdivision_id,
                )
            ),
        )
        .cte(name="geo_without_cities")
    )

    country_without_geo = (
        select(
            CountryPreference.user_id,
            cast(literal(None), Integer).label("city_id"),
            cast(literal(None), Float).label("longitude"),
            cast(literal(None), Float).label("latitude"),
            cast(literal(None), Integer).label("geo_subdivision_id"),
            CountryPreference.country_id,
        )
        .select_from(CountryPreference)
        .filter(
            CountryPreference.user_id == user_id,
            ~exists(
                select(1)
                .select_from(city_preferences)
                .where(
                    city_preferences.c.user_id == CountryPreference.user_id,
                    city_preferences.c.country_id == CountryPreference.country_id,
                )
            ),
            ~exists(
                select(1)
                .select_from(geos_without_cities)
                .where(
                    geos_without_cities.c.user_id == CountryPreference.user_id,
                    geos_without_cities.c.country_id == CountryPreference.country_id,
                )
            ),
        )
        .cte(name="country_without_geo")
    )

    result = (
        select(city_preferences)
        .union_all(
            select(geos_without_cities),
            select(country_without_geo),
        )
        .cte(name="result")
    )

    location_preferences = (
        select(
            literal(user_id).label("user_id"),
            func.coalesce(
                func.json_agg(
                    func.json_build_object(
                        "city_id",
                        result.c.city_id,
                        "latitude",
                        result.c.latitude,
                        "longitude",
                        result.c.longitude,
                        "geo_subdivision_id",
                        result.c.geo_subdivision_id,
                        "country_id",
                        result.c.country_id,
                    )
                ),
                cast(literal("[]"), JSON),
            ).label("location"),
        )
        .select_from(result)
        .filter(result.c.user_id == user_id)
        .group_by(literal(user_id))
        .cte(name="location_preferences")
    )

    return (
        select(
            User.id.label("user_id"),
            func.coalesce(
                select(func.array_agg(KeywordPreference.keyword))
                .filter(
                    KeywordPreference.user_id == user_id,
                    KeywordPreference.status == PreferenceFavoriteIgnore.FAVORITED,
                )
                .scalar_subquery(),
                literal([], ARRAY(String)),
            ).label("boost_words"),
            func.coalesce(
                select(func.array_agg(KeywordPreference.keyword))
                .filter(
                    KeywordPreference.user_id == user_id,
                    KeywordPreference.status == PreferenceFavoriteIgnore.EXCLUDED,
                )
                .scalar_subquery(),
                literal([], ARRAY(String)),
            ).label("penalize_words"),
            func.coalesce(
                location_preferences.c.location, cast(literal("[]"), JSON)
            ).label("location"),
            func.coalesce(
                select(func.array_agg(JobTitlePreference.job_title_id))
                .filter(
                    JobTitlePreference.user_id == user_id,
                )
                .scalar_subquery(),
                literal([], ARRAY(String)),
            ).label("job_title_ids"),
            func.coalesce(
                select(func.array_agg(EmploymentTypePreference.employment_type_id))
                .filter(EmploymentTypePreference.user_id == user_id)
                .scalar_subquery(),
                literal([], ARRAY(Integer)),
            ).label("employment_types"),
            func.coalesce(
                select(func.array_agg(WorkEnvironmentPreference.work_environment_id))
                .filter(WorkEnvironmentPreference.user_id == user_id)
                .scalar_subquery(),
                literal([], ARRAY(Integer)),
            ).label("work_environments"),
            func.coalesce(
                select(func.array_agg(CompanyPreference.company_id))
                .filter(
                    CompanyPreference.user_id == user_id,
                    CompanyPreference.status == PreferenceFavoriteIgnore.FAVORITED,
                )
                .scalar_subquery(),
                literal([], ARRAY(Integer)),
            ).label("favorite_companies"),
            func.coalesce(
                select(func.array_agg(CompanyPreference.company_id))
                .filter(
                    CompanyPreference.user_id == user_id,
                    CompanyPreference.status == PreferenceFavoriteIgnore.EXCLUDED,
                )
                .scalar_subquery(),
                literal([], ARRAY(Integer)),
            ).label("excluded_companies"),
            User.preferences__minimum_salary.label("minimum_salary"),
            User.preferences__minimum_years_of_experience.label(
                "minimum_years_of_experience"
            ),
            User.preferences__maximum_years_of_experience.label(
                "maximum_years_of_experience"
            ),
            exists(
                select(1)
                .select_from(WorkEnvironmentPreference)
                .join(WorkEnvironment)
                .where(
                    WorkEnvironment.name == "Remote",
                    WorkEnvironmentPreference.user_id == user_id,
                )
            ).label("wants_remote"),
            func.coalesce(
                select(
                    func.json_agg(
                        func.json_build_object(
                            "posting_id",
                            Application.posting_id,
                            "status",
                            Application.status,
                        )
                    )
                )
                .filter(Application.user_id == user_id)
                .scalar_subquery(),
                cast(literal("[]"), JSON),
            ).label("applications"),
        )
        .select_from(User)
        .join(location_preferences, literal(True), isouter=True)
        .where(User.id == user_id)
    )


async def get_cached_user_preferences(
    db: AsyncSession, user_id: UUID
) -> UserPreferencesSchema:
    db_prefs = (await db.execute(build_user_preferences_query(user_id))).one()

    return UserPreferencesSchema(
        user_id=db_prefs.user_id,
        boost_words=db_prefs.boost_words,
        penalize_words=db_prefs.penalize_words,
        location=db_prefs.location,
        field_and_title=db_prefs.field_and_title,
        employment_types=db_prefs.employment_types,
        work_environments=db_prefs.work_environments,
        company_sizes=db_prefs.company_sizes,
        favorite_companies=db_prefs.favorite_companies,
        favorite_company_industries=db_prefs.favorite_company_industries,
        excluded_companies=db_prefs.excluded_companies,
        excluded_company_industries=db_prefs.excluded_company_industries,
        minimum_salary=db_prefs.minimum_salary,
        show_jobs_without_employment_type=db_prefs.show_jobs_without_employment_type,
        minimum_years_of_experience=db_prefs.minimum_years_of_experience,
        maximum_years_of_experience=db_prefs.maximum_years_of_experience,
        show_jobs_without_years_of_experience=db_prefs.show_jobs_without_years_of_experience,
        show_jobs_without_salary=db_prefs.show_jobs_without_salary,
        free_text_job_titles=db_prefs.free_text_job_titles,
        show_jobs_without_work_environment=db_prefs.show_jobs_without_work_environment,
        wants_remote=db_prefs.wants_remote,
        exclusively_match__keywords=db_prefs.exclusively_match__keywords,
        exclusively_match__industry=db_prefs.exclusively_match__industry,
        exclusively_match__favorite_companies=db_prefs.exclusively_match__favorite_companies,
        applications=db_prefs.applications,
    )
