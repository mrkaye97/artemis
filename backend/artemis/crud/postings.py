from datetime import datetime, timezone
from enum import Enum
from typing import Any, cast
from uuid import UUID

from asyncpg.exceptions import UniqueViolationError
from bs4 import BeautifulSoup
from sqlalchemy import Result, func, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from artemis.common.asyncio import gather_max_concurrency
from artemis.common.core import remove_non_alphas
from artemis.crud.applications import list_application_status_by_posting_id
from artemis.crud.companies import get_companies
from artemis.crud.preferences.cache import get_cached_user_preferences
from artemis.crud.preferences.employment_type import list_employment_types
from artemis.crud.preferences.location import (
    list_cities,
    list_countries,
    list_geo_subdivisions,
)
from artemis.crud.preferences.work_environment import list_work_environments
from artemis.db import models
from artemis.db.database import with_query_name_otel_attr
from artemis.db.models import ApplicationStatus
from artemis.types.internal.crud.applications import (
    Application,
    ApplicationPostingTuple,
)
from artemis.types.internal.crud.postings import (
    Posting,
    PostingCreate,
    PostingMatchStatus,
    PostingResponse,
    PostingUpdate,
    PostingWithCompany,
)
from artemis.types.internal.crud.preferences import UserPreferencesSchema


class OrderByDirection(str, Enum):
    ASC = "asc"
    DESC = "desc"


class OrderByColumn(str, Enum):
    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"
    COMPANY = "company"
    STATUS = "status"
    JOB_TITLE = "job_title"


def validate_posting(posting: models.Posting) -> Posting:
    return Posting(
        id=posting.id,
        company_id=posting.company_id,
        link_text=posting.link_text,
        link_href=posting.link_href,
        is_open=posting.is_open,
        city_id=posting.city_id,
        country_id=posting.country_id,
        geo_subdivision_id=posting.geo_subdivision_id,
        salary__minimum=posting.salary__minimum,
        salary__maximum=posting.salary__maximum,
        years_of_experience=posting.years_of_experience,
        work_environment_id=posting.work_environment_id,
        employment_type_id=posting.employment_type_id,
        job_title_synonym_id=posting.job_title_synonym_id,
        content__html=posting.content__html,
        content__text=posting.content__text,
        created_at=posting.created_at,
        updated_at=posting.updated_at,
        last_opened_at=posting.last_opened_at,
        last_closed_at=posting.last_closed_at,
    )


def validate_maybe_posting(posting: models.Posting | None) -> Posting | None:
    if not posting:
        return None

    return validate_posting(posting)


@with_query_name_otel_attr
async def get_posting(db: AsyncSession, posting_id: UUID) -> Posting | None:
    posting = (
        await db.execute(select(models.Posting).filter(models.Posting.id == posting_id))
    ).scalar()

    if not posting:
        return None

    return validate_posting(posting)


@with_query_name_otel_attr
async def get_unvalidated_posting(db: AsyncSession, posting_id: UUID) -> models.Posting:
    return (
        await db.execute(select(models.Posting).filter(models.Posting.id == posting_id))
    ).scalar_one()


@with_query_name_otel_attr
async def get_posting_by_link(db: AsyncSession, link_href: str) -> Posting | None:
    return validate_maybe_posting(
        await db.scalar(
            select(models.Posting).filter(models.Posting.link_href == link_href)
        )
    )


@with_query_name_otel_attr
async def get_postings_single_company(
    db: AsyncSession,
    company_id: UUID,
    only_open: bool,
    skip: int = 0,
    limit: int | None = None,
) -> list[Posting]:
    base = (
        select(models.Posting)
        .filter(
            models.Posting.company_id == company_id,
        )
        .offset(skip)
        .limit(limit)
    )

    if only_open:
        base = base.filter(models.Posting.is_open)

    return [validate_posting(x) for x in (await db.scalars(base))]


@with_query_name_otel_attr
async def create_posting(db: AsyncSession, posting: PostingCreate) -> Posting:
    db_posting = models.Posting(
        company_id=posting.company_id,
        link_text=posting.link_text,
        link_href=posting.link_href,
        is_open=posting.is_open,
        city__freetext=posting.city__freetext,
        country__freetext=posting.country__freetext,
        city_id=posting.city_id,
        country_id=posting.country_id,
        geo_subdivision_id=posting.geo_subdivision_id,
        salary__minimum=posting.salary__minimum,
        salary__maximum=posting.salary__maximum,
        years_of_experience=posting.years_of_experience,
        work_environment_id=posting.work_environment_id,
        employment_type_id=posting.employment_type_id,
        job_title_synonym_id=posting.job_title_synonym_id,
        content__html=posting.content__html,
        content__text=remove_non_alphas(
            BeautifulSoup(posting.content__html, "html.parser").get_text(" ")
        )
        if posting.content__html
        else None,
    )

    db.add(db_posting)

    try:
        await db.commit()
    except IntegrityError as e:
        if e.orig and isinstance(e.orig.__cause__, UniqueViolationError):
            await db.rollback()

            existing_posting = await get_posting_by_link(
                db, link_href=posting.link_href
            )

            assert existing_posting is not None

            return existing_posting

    refetched = await get_posting_by_link(db, link_href=posting.link_href)

    if not refetched:
        raise Exception("Failed to refetch posting after creation")

    return refetched


@with_query_name_otel_attr
async def update_posting(
    db: AsyncSession,
    id: UUID,
    updates: PostingUpdate,
) -> Posting | None:
    await db.execute(
        update(models.Posting)
        .where(models.Posting.id == id)
        .values(
            **updates.model_dump(exclude_unset=True),
        )
    )

    await db.commit()

    posting = await get_posting(db, posting_id=id)

    return posting


@with_query_name_otel_attr
async def _get_interacted_postings(
    db: AsyncSession,
    user_id: UUID,
    limit: int,
    offset: int,
    statuses: list[ApplicationStatus],
    since: datetime = datetime(1970, 1, 1, tzinfo=timezone.utc),
) -> tuple[list[models.Posting], int]:
    base = (
        select(models.Posting)
        .where(
            models.Posting.is_open,
            models.Posting.last_opened_at >= since,
            models.Posting.id.in_(
                select(models.Application.posting_id).where(
                    models.Application.user_id == user_id,
                    models.Application.status.in_(statuses),
                )
            ),
        )
        .order_by(models.Posting.last_opened_at.desc())
    )

    query = base.limit(limit).offset(offset)
    count_query = select(func.count()).select_from(base.subquery())

    (pq, cq) = await gather_max_concurrency(
        *[
            db.execute(
                query,
            ),
            db.execute(count_query),
        ],
        max_concurrency=2,
    )

    postings = [p for p in cast(Result[Any], pq).scalars()]
    count = cast(int, cast(Result[Any], cq).scalar_one())

    return postings, count


def keywords_to_tsquery(keywords: list[str]) -> str | None:
    if not keywords:
        return None

    cleaned = [
        kw.strip().replace("'", "''").replace("&", "").replace("|", "").replace("!", "")
        for kw in keywords
        if kw.strip()
    ]

    if not cleaned:
        return None

    return " | ".join(cleaned)


@with_query_name_otel_attr
async def _get_matched_postings(
    db: AsyncSession,
    user_preferences: UserPreferencesSchema,
    limit: int,
    offset: int,
    since: datetime = datetime(1970, 1, 1, tzinfo=timezone.utc),
    only_favorite_companies: bool = False,
) -> tuple[list[models.Posting], int]:
    favorite_company_filter = (
        "AND p.company_id = ANY(:favorite_company_ids)"
        if only_favorite_companies
        else ""
    )

    base = f"""
        WITH candidates AS MATERIALIZED (
            SELECT *
            FROM posting p
            WHERE
                p.is_open = true
                AND p.country_id = :country_id
                AND (COALESCE(array_length(:synonym_ids :: UUID[], 1), 0) = 0 OR p.job_title_synonym_id = ANY(:synonym_ids))
                AND p.employment_type_id = ANY(:employment_type_ids)
                AND p.work_environment_id = ANY(:work_environment_ids)
                AND NOT p.company_id = ANY(:excluded_company_ids)
                AND p.last_opened_at >= :since
                {favorite_company_filter}
        )
    """

    additional_conditions = """
        WHERE
            (
                salary__maximum IS NULL
                OR salary__maximum >= :min_salary_preference
            )
            AND (
                years_of_experience IS NULL
                OR (
                    years_of_experience <= :max_years_of_experience_preference
                    AND years_of_experience >= :min_years_of_experience_preference
                )
            )
            AND (
                :favorited_keywords_tsquery :: TEXT IS NULL
                OR content_search_vector @@ to_tsquery('english', :favorited_keywords_tsquery)
            )
            AND (
                :excluded_keywords_tsquery :: TEXT IS NULL
                OR NOT (content_search_vector @@ to_tsquery('english', :excluded_keywords_tsquery))
            )
            AND (
                id NOT IN (SELECT UNNEST(:excluded_posting_ids :: UUID[]))
            )
            AND (
                -- the posting is remote and the user prefers remote postings
                (
                    work_environment_id = (
                        SELECT id
                        FROM work_environment
                        WHERE name = 'Remote'
                        LIMIT 1
                    )
                    AND :wants_remote
                )
                -- the posting is in a preferred city
                OR city_id = ANY(:preferred_city_ids)
                -- or the user has no city preferences
                OR :has_no_city_preferences
                -- the posting is in a preferred geo and the user has no city preferences in that geo
                OR geo_subdivision_id = ANY(:preferred_geo_subdivision_ids)
            )
    """

    query = f"""
        {base}

        SELECT *
        FROM candidates

        {additional_conditions}

        ORDER BY
            last_opened_at DESC
        LIMIT :limit
        OFFSET :offset
    """

    count_query = f"""
        {base}
        SELECT COUNT(*)
        FROM candidates
        {additional_conditions}
        """

    params = {
        "user_id": str(user_preferences.user_id),
        "limit": limit,
        "offset": offset,
        "since": since,
        "country_id": str(user_preferences.country_id),
        "synonym_ids": [str(s) for s in user_preferences.title_synonyms],
        "employment_type_ids": [str(e) for e in user_preferences.employment_types],
        "work_environment_ids": [str(w) for w in user_preferences.work_environments],
        "favorite_company_ids": [str(c) for c in user_preferences.favorite_companies],
        "excluded_company_ids": [str(c) for c in user_preferences.excluded_companies],
        "min_salary_preference": user_preferences.minimum_salary or 0,
        "min_years_of_experience_preference": user_preferences.minimum_years_of_experience,
        "max_years_of_experience_preference": user_preferences.maximum_years_of_experience,
        "preferred_city_ids": [
            str(loc.city_lat_long_coords.city_id)
            for loc in user_preferences.location
            if loc.city_lat_long_coords
        ],
        "preferred_geo_subdivision_ids": [
            str(loc.geo_subdivision_id)
            for loc in user_preferences.location
            if loc.city_lat_long_coords is None
        ],
        "has_no_city_preferences": len(user_preferences.location) == 0,
        "wants_remote": user_preferences.wants_remote,
        "excluded_posting_ids": [
            str(app.posting_id)
            for app in user_preferences.applications
            if app.status == ApplicationStatus.EXCLUDED
        ],
        "favorited_keywords": [word for word in user_preferences.boost_words]
        if user_preferences.boost_words
        else None,
        "excluded_keywords": [word for word in user_preferences.penalize_words]
        if user_preferences.penalize_words
        else None,
        "favorited_keywords_tsquery": keywords_to_tsquery(user_preferences.boost_words),
        "excluded_keywords_tsquery": keywords_to_tsquery(
            user_preferences.penalize_words
        ),
    }

    (pq, cq) = await gather_max_concurrency(
        *[
            db.execute(
                text(
                    query,
                ),
                params,
            ),
            db.execute(
                text(
                    count_query,
                ),
                params,
            ),
        ],
        max_concurrency=2,
    )

    postings = [cast(Any, p) for p in pq.all()]

    count = cast(
        Any,
        cq.scalar_one(),
    )

    return postings, count


async def get_posting_matches(
    db: AsyncSession,
    user_id: UUID,
    limit: int,
    offset: int,
    status: PostingMatchStatus,
    since: datetime = datetime(1970, 1, 1, tzinfo=timezone.utc),
) -> PostingResponse:
    match status:
        case PostingMatchStatus.FAVORITE_COMPANIES:
            prefs = await get_cached_user_preferences(db, user_id)
            postings, count = await _get_matched_postings(
                db,
                user_preferences=prefs,
                limit=limit,
                offset=offset,
                since=since,
                only_favorite_companies=True,
            )
        case PostingMatchStatus.ALL:
            prefs = await get_cached_user_preferences(db, user_id)
            postings, count = await _get_matched_postings(
                db,
                user_preferences=prefs,
                limit=limit,
                offset=offset,
                since=since,
                only_favorite_companies=False,
            )
        case PostingMatchStatus.SAVED:
            postings, count = await _get_interacted_postings(
                db,
                user_id=user_id,
                limit=limit,
                offset=offset,
                statuses=[ApplicationStatus.SAVED],
                since=since,
            )
        case PostingMatchStatus.EXCLUDED:
            postings, count = await _get_interacted_postings(
                db,
                user_id=user_id,
                limit=limit,
                offset=offset,
                statuses=[ApplicationStatus.EXCLUDED],
                since=since,
            )
        case PostingMatchStatus.APPLIED:
            postings, count = await _get_interacted_postings(
                db,
                user_id=user_id,
                limit=limit,
                offset=offset,
                statuses=[
                    ApplicationStatus.APPLIED,
                    ApplicationStatus.GHOSTED,
                    ApplicationStatus.INTERVIEWING,
                    ApplicationStatus.OFFER_RECEIVED,
                    ApplicationStatus.OFFER_ACCEPTED,
                    ApplicationStatus.OFFER_DECLINED,
                    ApplicationStatus.WITHDREW,
                    ApplicationStatus.REJECTED,
                ],
                since=since,
            )
        case _:
            raise Exception("Only ALL status is implemented in SQL version")

    ps = await populate_posting_metadata(db, user_id, postings)

    return PostingResponse(postings=ps, total=count)


async def populate_posting_metadata(
    db: AsyncSession,
    user_id: UUID | None,
    postings: list[models.Posting],
    include_content: bool = False,
) -> list[PostingWithCompany]:
    work_environment_id_to_name = {
        w.id: w.name for w in await list_work_environments(db)
    }
    employment_type_id_to_name = {e.id: e.name for e in await list_employment_types(db)}

    city_id_to_name = {
        c.id: c.name
        for c in await list_cities(db, ids=[p.city_id for p in postings if p.city_id])
    }
    geo_subdivision_id_to_name = {
        g.id: g.name
        for g in await list_geo_subdivisions(
            db, ids=[p.geo_subdivision_id for p in postings if p.geo_subdivision_id]
        )
    }
    country_id_to_name = {
        c.id: c.name
        for c in await list_countries(
            db, ids=[p.country_id for p in postings if p.country_id]
        )
    }
    company_id_to_company = {
        c.id: c
        for c in await get_companies(db=db, ids=[p.company_id for p in postings])
    }
    posting_to_app_status = (
        await list_application_status_by_posting_id(
            db, user_id, [p.id for p in postings]
        )
        if user_id
        else {}
    )

    return [
        PostingWithCompany(
            id=p.id,
            company_id=p.company_id,
            link_text=p.link_text,
            link_href=p.link_href,
            created_at=p.created_at,
            updated_at=p.updated_at,
            city=city_id_to_name.get(p.city_id) if p.city_id else None,
            city_id=p.city_id,
            country=country_id_to_name.get(p.country_id),
            country_id=p.country_id,
            geo_subdivision=geo_subdivision_id_to_name.get(p.geo_subdivision_id)
            if p.geo_subdivision_id
            else None,
            geo_subdivision_id=p.geo_subdivision_id,
            is_remote=work_environment_id_to_name.get(p.work_environment_id, "").lower()
            == "remote",
            is_open=p.is_open,
            salary__maximum=p.salary__maximum,
            salary__minimum=p.salary__minimum,
            years_of_experience=p.years_of_experience,
            work_environment=work_environment_id_to_name.get(p.work_environment_id),
            work_environment_id=p.work_environment_id,
            employment_type=employment_type_id_to_name.get(p.employment_type_id),
            employment_type_id=p.employment_type_id,
            job_title_synonym_id=p.job_title_synonym_id,
            content__html=p.content__html if include_content else None,
            content__text=p.content__text if include_content else None,
            last_closed_at=p.last_closed_at,
            last_opened_at=p.last_opened_at,
            company=company_id_to_company[p.company_id],
            is_saved_posting=(
                posting_to_app_status.get(p.id)
                in [
                    ApplicationStatus.SAVED,
                    ApplicationStatus.APPLIED,
                    ApplicationStatus.INTERVIEWING,
                    ApplicationStatus.GHOSTED,
                    ApplicationStatus.OFFER_ACCEPTED,
                    ApplicationStatus.OFFER_DECLINED,
                    ApplicationStatus.OFFER_RECEIVED,
                    ApplicationStatus.WITHDREW,
                    ApplicationStatus.REJECTED,
                ]
            )
            or False,
            is_applied_posting=(
                posting_to_app_status.get(p.id)
                in [
                    ApplicationStatus.APPLIED,
                    ApplicationStatus.INTERVIEWING,
                    ApplicationStatus.GHOSTED,
                    ApplicationStatus.OFFER_ACCEPTED,
                    ApplicationStatus.OFFER_DECLINED,
                    ApplicationStatus.OFFER_RECEIVED,
                    ApplicationStatus.WITHDREW,
                    ApplicationStatus.REJECTED,
                ]
            )
            or False,
            is_ignored_posting=(
                posting_to_app_status.get(p.id) == ApplicationStatus.EXCLUDED
            )
            or False,
        )
        for p in postings
    ]


async def get_single_company_postings(
    db: AsyncSession,
    user_id: UUID | None,
    company_id: UUID | None,
    limit: int,
    offset: int,
    since: datetime = datetime(2023, 1, 1, tzinfo=timezone.utc),
) -> PostingResponse:
    postings = [
        p.t[0]
        for p in (
            await db.execute(
                select(
                    models.Posting,
                )
                .where(
                    models.Posting.is_open,
                    models.Posting.company_id == company_id,
                    models.Posting.last_opened_at >= since,
                )
                .limit(limit)
                .offset(offset)
            )
        ).all()
    ]

    populated = await populate_posting_metadata(db, user_id=user_id, postings=postings)

    return PostingResponse(postings=populated, total=len(populated))


def order_by_column_to_sqlalchemy_column(
    order_by_column: OrderByColumn,
) -> InstrumentedAttribute[Any]:
    match order_by_column:
        case OrderByColumn.CREATED_AT:
            return models.Application.created_at
        case OrderByColumn.UPDATED_AT:
            return models.Application.updated_at
        case OrderByColumn.COMPANY:
            return models.Company.name
        case OrderByColumn.STATUS:
            return models.Application.status
        case OrderByColumn.JOB_TITLE:
            return models.Posting.link_text
        case _:
            raise Exception("Unsupported order by column")


async def list_applications_with_posting_details(
    db: AsyncSession,
    user_id: UUID,
    statuses: list[models.ApplicationStatus] | None = None,
    order_by_column: OrderByColumn = OrderByColumn.UPDATED_AT,
    order_by_direction: OrderByDirection = OrderByDirection.DESC,
) -> list[ApplicationPostingTuple]:
    base = (
        select(models.Application, models.Posting)
        .join(models.Posting, models.Application.posting_id == models.Posting.id)
        .join(models.Company, models.Posting.company_id == models.Company.id)
        .filter(
            models.Application.user_id == user_id,
            models.Application.status != ApplicationStatus.EXCLUDED,
        )
    )

    if statuses:
        base = base.filter(models.Application.status.in_(statuses))

    order_by = order_by_column_to_sqlalchemy_column(order_by_column)
    if order_by_direction == "desc":
        base = base.order_by(order_by.desc())
    else:
        base = base.order_by(order_by.asc())

    tuples = (await db.execute(base)).all()
    applications = [app.t[0] for app in tuples]
    db_postings = [app.t[1] for app in tuples]
    postings = await populate_posting_metadata(db, user_id, db_postings)

    return [
        ApplicationPostingTuple(
            application=Application(
                posting_id=application.posting_id,
                user_id=user_id,
                status=application.status,
                created_at=application.created_at,
                updated_at=application.updated_at,
            ),
            posting=posting,
        )
        for (application, posting) in zip(applications, postings)
    ]
