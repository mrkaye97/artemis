from datetime import datetime, timezone
from typing import cast
from uuid import UUID

from asyncpg.exceptions import UniqueViolationError
from bs4 import BeautifulSoup
from sqlalchemy import func, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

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
from artemis.db.models import ApplicationStatus
from artemis.types.internal.crud.postings import (
    Posting,
    PostingCreate,
    PostingMatchStatus,
    PostingResponse,
    PostingUpdate,
    PostingWithCompany,
)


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


async def get_posting(db: AsyncSession, posting_id: UUID) -> Posting:
    return validate_posting(
        (
            await db.execute(
                select(models.Posting).filter(models.Posting.id == posting_id)
            )
        ).scalar_one()
    )


async def get_unvalidated_posting(db: AsyncSession, posting_id: UUID) -> models.Posting:
    return (
        await db.execute(select(models.Posting).filter(models.Posting.id == posting_id))
    ).scalar_one()


async def get_posting_by_link(db: AsyncSession, link_href: str) -> Posting | None:
    return validate_maybe_posting(
        await db.scalar(
            select(models.Posting).filter(models.Posting.link_href == link_href)
        )
    )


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


async def update_posting(
    db: AsyncSession,
    id: UUID,
    updates: PostingUpdate,
) -> Posting:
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

    postings = [
        p
        for p in (
            await db.execute(
                query,
            )
        ).scalars()
    ]
    count = (await db.execute(count_query)).scalar_one()

    return postings, count


async def _get_matched_postings(
    db: AsyncSession,
    user_id: UUID,
    limit: int,
    offset: int,
    status: PostingMatchStatus,
    since: datetime = datetime(1970, 1, 1, tzinfo=timezone.utc),
) -> tuple[list[models.Posting], int]:
    prefs = await get_cached_user_preferences(db, user_id)
    print(prefs.location)

    base = """
        WITH candidates AS MATERIALIZED (
            SELECT *
            FROM posting p
            WHERE
                p.is_open = true
                AND p.country_id = :country_id
                AND p.job_title_synonym_id = ANY(:synonym_ids)
                AND p.employment_type_id = ANY(:employment_type_ids)
                AND p.work_environment_id = ANY(:work_environment_ids)
                AND NOT p.company_id = ANY(:excluded_company_ids)
                AND (
                    p.salary__maximum IS NULL
                    OR p.salary__maximum >= :min_salary_preference
                )
                AND (
                    p.years_of_experience IS NULL
                    OR (
                        p.years_of_experience <= :max_years_of_experience_preference
                        AND p.years_of_experience >= :min_years_of_experience_preference
                    )
                )
                AND (
                    EXISTS (
                        SELECT 1
                        FROM preferences__keyword pk
                        WHERE
                            pk.user_id = :user_id
                            AND pk.status = 'FAVORITED'
                            AND p.link_text ILIKE '%' || pk.keyword || '%'
                    )
                    OR NOT EXISTS (
                        SELECT 1
                        FROM preferences__keyword
                        WHERE
                            user_id = :user_id
                            AND status = 'FAVORITED'
                    )
                )
                AND NOT EXISTS (
                    SELECT 1
                    FROM preferences__keyword pk
                    WHERE
                        pk.user_id = :user_id
                        AND pk.status = 'EXCLUDED'
                        AND p.link_text ILIKE '%' || pk.keyword || '%'
                )
                AND (
                   p.id NOT IN (SELECT UNNEST(:excluded_posting_ids :: UUID[]))
                )
                AND (
                    -- the posting is remote and the user prefers remote postings
                    (
                        p.work_environment_id = (
                            SELECT id
                            FROM work_environment
                            WHERE name = 'Remote'
                            LIMIT 1
                        )
                        AND :wants_remote
                    )
                    -- the posting is in a preferred city
                    OR p.city_id = ANY(:preferred_city_ids)
                    -- or the user has no city preferences
                    OR :has_no_city_preferences
                    -- the posting is in a preferred geo and the user has no city preferences in that geo
                    OR p.geo_subdivision_id = ANY(:preferred_geo_subdivision_ids)
                )
                AND p.last_opened_at >= :since
        )
    """

    query = (
        base
        + """\n
        SELECT *
        FROM candidates

        ORDER BY
            last_opened_at DESC
        LIMIT :limit
        OFFSET :offset
    """
    )

    count_query = (
        base
        + """\n
        SELECT COUNT(*)
        FROM candidates
        """
    )

    postings = [
        cast(models.Posting, p)
        for p in (
            await db.execute(
                text(
                    query,
                ),
                {
                    "user_id": str(user_id),
                    "limit": limit,
                    "offset": offset,
                    "since": since,
                    "country_id": str(prefs.country_id),
                    "synonym_ids": [str(s) for s in prefs.title_synonyms],
                    "employment_type_ids": [str(e) for e in prefs.employment_types],
                    "work_environment_ids": [str(w) for w in prefs.work_environments],
                    "excluded_company_ids": [str(c) for c in prefs.excluded_companies],
                    "min_salary_preference": prefs.minimum_salary or 0,
                    "min_years_of_experience_preference": prefs.minimum_years_of_experience,
                    "max_years_of_experience_preference": prefs.maximum_years_of_experience,
                    "preferred_city_ids": [
                        str(loc.city_lat_long_coords.city_id)
                        for loc in prefs.location
                        if loc.city_lat_long_coords
                    ],
                    "preferred_geo_subdivision_ids": [
                        str(loc.geo_subdivision_id) for loc in prefs.location
                    ],
                    "has_no_city_preferences": len(
                        [loc for loc in prefs.location if loc.city_lat_long_coords]
                    )
                    == 0,
                    "wants_remote": prefs.wants_remote,
                    "excluded_posting_ids": [
                        str(app.posting_id)
                        for app in prefs.applications
                        if app.status == ApplicationStatus.EXCLUDED
                    ],
                },
            )
        ).all()
    ]

    count = cast(
        int,
        (
            await db.execute(
                text(
                    count_query,
                ),
                {
                    "user_id": str(user_id),
                    "since": since,
                    "country_id": str(prefs.country_id),
                    "synonym_ids": [str(s) for s in prefs.title_synonyms],
                    "employment_type_ids": [str(e) for e in prefs.employment_types],
                    "work_environment_ids": [str(w) for w in prefs.work_environments],
                    "excluded_company_ids": [str(c) for c in prefs.excluded_companies],
                    "min_salary_preference": prefs.minimum_salary or 0,
                    "min_years_of_experience_preference": prefs.minimum_years_of_experience,
                    "max_years_of_experience_preference": prefs.maximum_years_of_experience,
                    "preferred_city_ids": [
                        str(loc.city_lat_long_coords.city_id)
                        for loc in prefs.location
                        if loc.city_lat_long_coords
                    ],
                    "preferred_geo_subdivision_ids": [
                        str(loc.geo_subdivision_id) for loc in prefs.location
                    ],
                    "has_no_city_preferences": len(
                        [loc for loc in prefs.location if loc.city_lat_long_coords]
                    )
                    == 0,
                    "wants_remote": prefs.wants_remote,
                    "excluded_posting_ids": [
                        str(app.posting_id)
                        for app in prefs.applications
                        if app.status == ApplicationStatus.EXCLUDED
                    ],
                },
            )
        ).scalar_one(),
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
        case PostingMatchStatus.ALL:
            postings, count = await _get_matched_postings(
                db,
                user_id=user_id,
                limit=limit,
                offset=offset,
                status=status,
                since=since,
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
    db: AsyncSession, user_id: UUID, postings: list[models.Posting]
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
    posting_to_app_status = await list_application_status_by_posting_id(
        db, user_id, [p.id for p in postings]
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
            content__html=p.content__html,
            content__text=p.content__text,
            last_closed_at=p.last_closed_at,
            last_opened_at=p.last_opened_at,
            company=company_id_to_company[p.company_id],
            is_saved_posting=posting_to_app_status.get(p.id) == ApplicationStatus.SAVED,
            is_applied_posting=posting_to_app_status.get(p.id)
            in [
                ApplicationStatus.APPLIED,
                ApplicationStatus.INTERVIEWING,
                ApplicationStatus.GHOSTED,
                ApplicationStatus.OFFER_ACCEPTED,
                ApplicationStatus.OFFER_DECLINED,
                ApplicationStatus.OFFER_RECEIVED,
                ApplicationStatus.WITHDREW,
                ApplicationStatus.REJECTED,
            ],
            is_ignored_posting=posting_to_app_status.get(p.id)
            == ApplicationStatus.EXCLUDED,
        )
        for p in postings
    ]


async def get_single_company_postings(
    db: AsyncSession,
    user_id: UUID,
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
