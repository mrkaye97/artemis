from typing import Any, ParamSpec, TypeVar
from uuid import UUID as PythonUUID

from sqlalchemy import (
    UUID,
    Float,
    Select,
    String,
    cast,
    column,
    exists,
    func,
    literal,
    select,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSON
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.db.database import with_query_name_otel_attr
from artemis.db.models import (
    Application,
    CompanyPreference,
    CountryPreference,
    EmploymentTypePreference,
    GeoSubdivision,
    GeoSubdivisionPreference,
    JobTitle,
    JobTitlePreference,
    JobTitleSynonym,
    KeywordPreference,
    PreferenceFavoriteIgnore,
    User,
    WorkEnvironment,
    WorkEnvironmentPreference,
)
from artemis.types.internal.crud.preferences import UserPreferencesSchema

P = ParamSpec("P")
R = TypeVar("R")


def build_user_preferences_query(user_id: str | None) -> Select[Any]:
    user_id_uuid = cast(literal(user_id), UUID)
    city_preferences = (
        select(
            column("user_id", UUID),
            column("city_id", UUID),
            column("longitude", Float),
            column("latitude", Float),
            column("geo_subdivision_id", UUID),
            column("country_id", UUID),
        )
        .select_from(
            text(
                """
            (
                WITH cities_from_preferences AS (
                    SELECT c.*
                    FROM city c
                    JOIN preferences__city p ON p.city_id = c.id
                    WHERE p.user_id = :user_id :: UUID
                ), candidates AS (
                    SELECT
                        c.*,
                        :user_id :: UUID AS user_id,
                        (
                            6371 * acos(
                                cos( radians(p.latitude) )
                                * cos( radians( c.latitude ) )
                                * cos( radians( c.longitude ) - radians(p.longitude) )
                                + sin( radians(p.latitude) )
                                * sin( radians( c.latitude ) )
                            )
                        ) as distance
                    FROM city c, cities_from_preferences p
                    WHERE
                        c.population >= 40000
                        AND c.latitude BETWEEN p.latitude - 1.5 AND p.latitude + 1.5
                        AND c.longitude BETWEEN p.longitude - 1.5 AND p.longitude + 1.5
                )

                SELECT
                    user_id,
                    id AS city_id,
                    longitude,
                    latitude,
                    geo_subdivision_id,
                    country_id
                FROM candidates
                WHERE distance <= 50
            ) AS subquery
            """
            ).bindparams(user_id=user_id)
        )
        .cte(name="city_prefs")
    )

    geos_without_cities = (
        select(
            GeoSubdivisionPreference.user_id,
            cast(literal(None), UUID).label("city_id"),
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

    result = (
        select(city_preferences)
        .union_all(
            select(geos_without_cities),
        )
        .cte(name="result")
    )

    location_preferences = (
        select(
            user_id_uuid.label("user_id"),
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
        .group_by(user_id_uuid)
        .cte(name="location_preferences")
    )

    return (
        select(
            User.id.label("user_id"),
            (
                select(CountryPreference.country_id)
                .where(CountryPreference.user_id == user_id)
                .limit(1)
                .scalar_subquery()
                .label("country_id")
            ),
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
                select(func.array_agg(JobTitleSynonym.id))
                .join(JobTitle, JobTitleSynonym.job_title_id == JobTitle.id)
                .join(
                    JobTitlePreference, JobTitlePreference.job_title_id == JobTitle.id
                )
                .filter(JobTitlePreference.user_id == user_id)
                .scalar_subquery(),
                literal([], ARRAY(UUID)),
            ).label("title_synonyms"),
            func.coalesce(
                select(func.array_agg(EmploymentTypePreference.employment_type_id))
                .filter(EmploymentTypePreference.user_id == user_id)
                .scalar_subquery(),
                literal([], ARRAY(UUID)),
            ).label("employment_types"),
            func.coalesce(
                select(func.array_agg(WorkEnvironmentPreference.work_environment_id))
                .filter(WorkEnvironmentPreference.user_id == user_id)
                .scalar_subquery(),
                literal([], ARRAY(UUID)),
            ).label("work_environments"),
            func.coalesce(
                select(func.array_agg(CompanyPreference.company_id))
                .filter(
                    CompanyPreference.user_id == user_id,
                    CompanyPreference.status == PreferenceFavoriteIgnore.FAVORITED,
                )
                .scalar_subquery(),
                literal([], ARRAY(UUID)),
            ).label("favorite_companies"),
            func.coalesce(
                select(func.array_agg(CompanyPreference.company_id))
                .filter(
                    CompanyPreference.user_id == user_id,
                    CompanyPreference.status == PreferenceFavoriteIgnore.EXCLUDED,
                )
                .scalar_subquery(),
                literal([], ARRAY(UUID)),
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
                            "created_at",
                            Application.created_at,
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


@with_query_name_otel_attr
async def get_cached_user_preferences(
    db: AsyncSession, user_id: PythonUUID
) -> UserPreferencesSchema:
    db_prefs = (await db.execute(build_user_preferences_query(str(user_id)))).one()

    return UserPreferencesSchema(
        user_id=db_prefs.user_id,
        country_id=db_prefs.country_id,
        boost_words=db_prefs.boost_words,
        penalize_words=db_prefs.penalize_words,
        location=db_prefs.location,
        title_synonyms=db_prefs.title_synonyms,
        employment_types=db_prefs.employment_types,
        work_environments=db_prefs.work_environments,
        favorite_companies=db_prefs.favorite_companies,
        excluded_companies=db_prefs.excluded_companies,
        minimum_salary=db_prefs.minimum_salary,
        minimum_years_of_experience=db_prefs.minimum_years_of_experience,
        maximum_years_of_experience=db_prefs.maximum_years_of_experience,
        wants_remote=db_prefs.wants_remote,
        applications=db_prefs.applications,
    )
