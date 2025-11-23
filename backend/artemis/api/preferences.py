from uuid import UUID

from fastapi import APIRouter

from artemis.common.asyncio import gather_max_concurrency
from artemis.common.dependencies import Session
from artemis.common.dependencies import User as UserDependency
from artemis.crud import users as u
from artemis.crud.preferences.companies import (
    create_company_preference,
    delete_company_preference,
    get_all_company_preferences_for_user,
)
from artemis.crud.preferences.employment_type import (
    create_employment_type_preference,
    delete_employment_type_preference,
    get_employment_type_preferences_for_user,
    list_employment_types,
)
from artemis.crud.preferences.job_title import (
    create_job_title_preference,
    delete_job_title_preference,
    get_job_title_preferences_for_user,
    list_job_fields,
    list_job_titles,
)
from artemis.crud.preferences.keywords import (
    create_keyword_preference,
    delete_keyword_preference,
    get_user_keyword_preferences,
)
from artemis.crud.preferences.location import (
    create_city_preference,
    create_country_preference,
    create_geo_subdivision_preference,
    delete_city_preference,
    delete_country_preference,
    delete_geo_subdivision_preference,
    get_user_city_preferences,
    get_user_country_preferences,
    get_user_geo_subdivision_preferences,
    list_cities,
    list_countries,
    list_geo_subdivisions,
)
from artemis.crud.preferences.work_environment import (
    create_work_environment_preference,
    delete_work_environment_preference,
    get_work_environment_preferences_for_user,
    list_work_environments,
)
from artemis.types.client.request import (
    CityPreferencePost,
    CompanyPreferencePost,
    CountryPreferencePost,
    EmploymentTypePreferencePost,
    GeoSubdivisionPreferencePost,
    JobTitlePreferencePost,
    KeywordPreferencePost,
    UserPatch,
    WorkEnvironmentPreferencePost,
)
from artemis.types.client.response import (
    AllPreferences,
    City,
    CityPreference,
    CompanyPreference,
    Country,
    CountryPreference,
    CustomResponseMessage,
    EmploymentType,
    EmploymentTypePreference,
    GeoSubdivision,
    GeoSubdivisionPreference,
    JobField,
    JobTitle,
    JobTitlePreference,
    KeywordPreference,
    User,
    WorkEnvironment,
    WorkEnvironmentPreference,
)

router = APIRouter(prefix="/api")


@router.get("/preferences")
async def get_all_preferences(
    user: UserDependency,
    db: Session,
) -> AllPreferences:
    (
        keywords,
        companies,
        employment_type_prefs,
        job_title_prefs,
        work_environment_prefs,
        country_prefs,
        subdivision_prefs,
        city_prefs,
        all_employment_types,
        all_job_titles,
        all_job_fields,
        all_work_environments,
        all_countries,
    ) = await gather_max_concurrency(
        get_user_keyword_preferences(db, user_id=user.id),
        get_all_company_preferences_for_user(db, user_id=user.id),
        get_employment_type_preferences_for_user(db, user_id=user.id),
        get_job_title_preferences_for_user(db, user_id=user.id),
        get_work_environment_preferences_for_user(db, user_id=user.id),
        get_user_country_preferences(db, user_id=user.id),
        get_user_geo_subdivision_preferences(db, user_id=user.id),
        get_user_city_preferences(db, user_id=user.id),
        list_employment_types(db),
        list_job_titles(db),
        list_job_fields(db),
        list_work_environments(db),
        list_countries(db),
        max_concurrency=5,
    )

    return AllPreferences(
        user=user,
        keywords=keywords,
        companies=companies,
        employment_types=employment_type_prefs,
        job_titles=job_title_prefs,
        work_environments=work_environment_prefs,
        countries=country_prefs,
        subdivisions=subdivision_prefs,
        cities=city_prefs,
        all_employment_types=all_employment_types,
        all_job_titles=all_job_titles,
        all_job_fields=all_job_fields,
        all_work_environments=all_work_environments,
        all_countries=all_countries,
    )


@router.get("/preferences/keywords")
async def read_user_keyword_preferences(
    user: UserDependency,
    db: Session,
) -> list[KeywordPreference]:
    return await get_user_keyword_preferences(db, user_id=user.id)


@router.post("/preferences/keywords")
async def add_boost_keyword_preference(
    body: KeywordPreferencePost,
    user: UserDependency,
    db: Session,
) -> bool:
    await create_keyword_preference(
        db,
        user_id=user.id,
        keyword=body.keyword,
        status=body.status,
    )

    return True


@router.delete("/preferences/keywords")
async def remove_boost_keyword_preference(
    keyword: str,
    user: UserDependency,
    db: Session,
) -> bool:
    await delete_keyword_preference(
        db,
        user_id=user.id,
        keyword=keyword,
    )

    return True


@router.patch(
    "/preferences/user",
    responses={404: {"model": CustomResponseMessage}},
)
async def update_preferences(
    body: UserPatch,
    user: UserDependency,
    db: Session,
) -> User:
    return await u.update_user(
        db,
        id=user.id,
        updates=body,
    )


@router.get("/preferences/user")
async def show_preferences(
    user: UserDependency,
) -> User | None:
    return user


@router.get("/preferences/company")
async def get_user_company_preferences(
    user: UserDependency,
    db: Session,
) -> list[CompanyPreference]:
    return await get_all_company_preferences_for_user(db, user_id=user.id)


@router.post("/preferences/company")
async def update_user_company_preferences(
    body: CompanyPreferencePost,
    user: UserDependency,
    db: Session,
) -> bool:
    await create_company_preference(
        db,
        company_id=body.company_id,
        user_id=user.id,
        status=body.status,
    )

    return True


@router.delete("/preferences/company")
async def delete_user_company_preferences(
    company_id: UUID,
    user: UserDependency,
    db: Session,
) -> bool:
    await delete_company_preference(db, user_id=user.id, company_id=company_id)

    return True


@router.get("/employment-types")
async def read_employment_types(
    db: Session,
) -> list[EmploymentType]:
    return await list_employment_types(db)


@router.get("/preferences/employment-type")
async def read_user_employment_type_preferences(
    user: UserDependency,
    db: Session,
) -> list[EmploymentTypePreference]:
    return await get_employment_type_preferences_for_user(
        db,
        user_id=user.id,
    )


@router.post("/preferences/employment-type")
async def create_user_employment_type_preference(
    body: EmploymentTypePreferencePost,
    user: UserDependency,
    db: Session,
) -> bool:
    await create_employment_type_preference(
        db,
        user_id=user.id,
        employment_type_id=body.employment_type_id,
    )

    return True


@router.delete("/preferences/employment-type/{employment_type_id}")
async def delete_user_employment_type_preference(
    employment_type_id: UUID,
    user: UserDependency,
    db: Session,
) -> bool:
    await delete_employment_type_preference(
        db,
        employment_type_id=employment_type_id,
        user_id=user.id,
    )

    return True


@router.get("/fields")
async def read_job_fields(
    db: Session,
) -> list[JobField]:
    return await list_job_fields(db)


@router.get("/titles")
async def read_job_titles(
    db: Session,
) -> list[JobTitle]:
    return await list_job_titles(db)


@router.get("/preferences/title")
async def read_user_job_title_preferences(
    user: UserDependency,
    db: Session,
) -> list[JobTitlePreference]:
    return await get_job_title_preferences_for_user(
        db,
        user_id=user.id,
    )


@router.post("/preferences/title")
async def create_user_job_title_preference(
    body: JobTitlePreferencePost,
    user: UserDependency,
    db: Session,
) -> bool:
    await create_job_title_preference(
        db,
        user_id=user.id,
        job_title_id=body.job_title_id,
    )

    return True


@router.delete("/preferences/title/{job_title_id}")
async def delete_user_job_title_preference(
    job_title_id: UUID,
    user: UserDependency,
    db: Session,
) -> bool:
    await delete_job_title_preference(
        db,
        job_title_id=job_title_id,
        user_id=user.id,
    )

    return True


@router.get(
    "/work-environments",
)
async def read_work_environments(
    db: Session,
) -> list[WorkEnvironment]:
    return await list_work_environments(db)


@router.get(
    "/preferences/work-environment",
)
async def read_user_work_environment_preferences(
    user: UserDependency,
    db: Session,
) -> list[WorkEnvironmentPreference]:
    return await get_work_environment_preferences_for_user(db, user_id=user.id)


@router.post("/preferences/work-environment")
async def create_user_work_environment_preference(
    body: WorkEnvironmentPreferencePost,
    user: UserDependency,
    db: Session,
) -> bool:
    await create_work_environment_preference(
        db,
        user_id=user.id,
        work_environment_id=body.work_environment_id,
    )

    return True


@router.delete("/preferences/work-environment/{work_environment_id}")
async def delete_user_work_environment_preference(
    work_environment_id: UUID,
    user: UserDependency,
    db: Session,
) -> bool:
    await delete_work_environment_preference(
        db,
        work_environment_id=work_environment_id,
        user_id=user.id,
    )

    return True


@router.get("/cities")
async def read_cities(
    db: Session,
    country_id: UUID | None = None,
    geo_subdivision_ids: list[UUID] | None = None,
) -> list[City]:
    return await list_cities(
        db,
        country_id=country_id,
        geo_subdivision_ids=geo_subdivision_ids,
    )


@router.get("/countries")
async def read_countries(
    db: Session,
) -> list[Country]:
    return await list_countries(db)


@router.get("/subdivisions")
async def read_geo_subdivisions(
    db: Session, country_id: UUID | None = None
) -> list[GeoSubdivision]:
    return await list_geo_subdivisions(db, country_id=country_id)


@router.get("/preferences/city")
async def read_user_city_preferences(
    user: UserDependency,
    db: Session,
) -> list[CityPreference]:
    return await get_user_city_preferences(db, user_id=user.id)


@router.get("/preferences/country")
async def read_user_country_preferences(
    user: UserDependency,
    db: Session,
) -> list[CountryPreference]:
    return await get_user_country_preferences(db, user_id=user.id)


@router.get("/preferences/subdivision")
async def read_user_geo_subdivision_preferences(
    user: UserDependency,
    db: Session,
) -> list[GeoSubdivisionPreference]:
    return await get_user_geo_subdivision_preferences(db, user_id=user.id)


@router.post("/preferences/city")
async def create_user_city_preference(
    body: CityPreferencePost,
    user: UserDependency,
    db: Session,
) -> bool:
    await create_city_preference(
        db,
        user_id=user.id,
        city_id=body.city_id,
    )

    return True


@router.post("/preferences/country")
async def create_user_country_preference(
    body: CountryPreferencePost,
    user: UserDependency,
    db: Session,
) -> bool:
    await create_country_preference(
        db,
        user_id=user.id,
        country_id=body.country_id,
    )

    return True


@router.post("/preferences/subdivision")
async def create_user_geo_subdivision_preference(
    body: GeoSubdivisionPreferencePost,
    user: UserDependency,
    db: Session,
) -> bool:
    await create_geo_subdivision_preference(
        db,
        user_id=user.id,
        geo_subdivision_id=body.geo_subdivision_id,
    )

    return True


@router.delete("/preferences/city/{city_id}")
async def delete_user_city_preference(
    city_id: UUID,
    user: UserDependency,
    db: Session,
) -> bool:
    await delete_city_preference(
        db,
        user_id=user.id,
        city_id=city_id,
    )

    return True


@router.delete("/preferences/country/{country_id}")
async def delete_user_country_preference(
    country_id: UUID,
    user: UserDependency,
    db: Session,
) -> bool:
    await delete_country_preference(
        db,
        user_id=user.id,
        country_id=country_id,
    )

    return True


@router.delete("/preferences/subdivision/{geo_subdivision_id}")
async def delete_user_geo_subdivision_preference(
    geo_subdivision_id: UUID,
    user: UserDependency,
    db: Session,
) -> bool:
    await delete_geo_subdivision_preference(
        db,
        user_id=user.id,
        geo_subdivision_id=geo_subdivision_id,
    )

    return True
