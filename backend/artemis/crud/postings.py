from datetime import datetime, timezone
from typing import cast
from uuid import UUID

from asyncpg.exceptions import UniqueViolationError
from bs4 import BeautifulSoup
from sqlalchemy import select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.common.core import remove_non_alphas
from artemis.crud.applications import list_application_status_by_posting_id
from artemis.crud.companies import get_companies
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
            query = """
                WITH candidates AS (
                    SELECT *
                    FROM posting p
                    WHERE
                        p.is_open
                        AND p.company_id NOT IN (
                            SELECT company_id
                            FROM preferences__company
                            WHERE
                                user_id = :user_id
                                AND status <> 'EXCLUDED'
                        )
                        AND (
                            p.country_id = (
                                SELECT country_id
                                FROM preferences__country
                                WHERE user_id = :user_id
                                LIMIT 1
                            )
                            OR NOT EXISTS (
                                SELECT 1
                                FROM preferences__country
                                WHERE user_id = :user_id
                            )
                        )
                        AND (
                            p.job_title_synonym_id IN (
                                SELECT s.id
                                FROM job_title_synonym s
                                JOIN job_title t ON s.job_title_id = t.id
                                WHERE t.id IN (
                                    SELECT job_title_id
                                    FROM preferences__job_title
                                    WHERE user_id = :user_id
                                )
                            )
                            OR NOT EXISTS (
                                SELECT 1
                                FROM preferences__job_title
                                WHERE user_id = :user_id
                            )
                        )
                        AND (
                            p.employment_type_id IN (
                                SELECT employment_type_id
                                FROM preferences__employment_type
                                WHERE user_id = :user_id
                            ) OR NOT EXISTS (
                                SELECT 1
                                FROM preferences__employment_type
                                WHERE user_id = :user_id
                            )
                        )
                        AND (
                            p.work_environment_id IN (
                                SELECT work_environment_id
                                FROM preferences__work_environment
                                WHERE user_id = :user_id
                            ) OR NOT EXISTS (
                                SELECT 1
                                FROM preferences__work_environment
                                WHERE user_id = :user_id
                            )
                        )
                ), posting_cities AS (
                    SELECT DISTINCT c.id, c.name, c.latitude, c.longitude, c.country_id, c.geo_subdivision_id
                    FROM city c
                    WHERE c.id IN (
                        SELECT city_id
                        FROM candidates
                    )
                ), preferred_cities AS (
                    SELECT id, name, latitude, longitude, country_id, geo_subdivision_id
                    FROM city
                    WHERE id IN (
                        SELECT city_id
                        FROM preferences__city
                        WHERE user_id = :user_id
                    )
                ), city_distances_to_preferred AS (
                    SELECT
                        c.id,
                        (
                            6371 * acos(
                                cos( radians(p.latitude) )
                                * cos( radians( c.latitude ) )
                                * cos( radians( c.longitude ) - radians(p.longitude) )
                                + sin( radians(p.latitude) )
                                * sin( radians( c.latitude ) )
                            )
                        ) as distance
                    FROM posting_cities c, preferred_cities p
                    WHERE c.id IS NOT NULL AND p.id IS NOT NULL AND c.latitude IS NOT NULL AND c.longitude IS NOT NULL AND p.latitude IS NOT NULL AND p.longitude IS NOT NULL
                ), near_enough_cities AS (
                    SELECT DISTINCT id
                    FROM city_distances_to_preferred
                    WHERE distance <= 80
                )

                SELECT *
                FROM candidates p
                WHERE
                    (
                        p.salary__maximum IS NULL
                        OR p.salary__maximum >= (
                            SELECT preferences__minimum_salary
                            FROM "user"
                            WHERE id = :user_id
                        )
                    )
                    AND (
                        p.years_of_experience IS NULL
                        OR (
                            p.years_of_experience <= (
                                SELECT preferences__maximum_years_of_experience
                                FROM "user"
                                WHERE id = :user_id
                            )
                            AND p.years_of_experience >= (
                                SELECT preferences__minimum_years_of_experience
                                FROM "user"
                                WHERE id = :user_id
                            )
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
                    AND p.id NOT IN (
                        SELECT posting_id
                        FROM application
                        WHERE
                            user_id = :user_id
                            AND status = 'EXCLUDED'
                    )
                    AND (
                        (p.city_id IS NULL AND p.geo_subdivision_id IS NULL)
                        OR p.city_id IN (
                            SELECT id
                            FROM near_enough_cities
                        )
                        OR NOT EXISTS (
                            SELECT 1
                            FROM preferences__city
                            WHERE user_id = :user_id
                        )
                        OR (
                            p.geo_subdivision_id IN (
                                SELECT gs.id
                                FROM geo_subdivision gs
                                JOIN preferences__geo_subdivision pg ON gs.id = pg.geo_subdivision_id
                                WHERE pg.user_id = :user_id
                            )
                            AND NOT EXISTS (
                                SELECT 1
                                FROM preferences__city
                                WHERE
                                    user_id = :user_id
                                    AND city_id IN (
                                        SELECT c.id
                                        FROM city c
                                        JOIN geo_subdivision gs ON c.geo_subdivision_id = gs.id
                                    )
                            )
                        )
                    )
                    AND p.last_opened_at >= :since
                ORDER BY
                    p.last_opened_at DESC
                LIMIT :limit
                OFFSET :offset
            """
            count_query = """
                WITH candidates AS (
                    SELECT *
                    FROM posting p
                    WHERE
                        p.is_open
                        AND p.company_id NOT IN (
                            SELECT company_id
                            FROM preferences__company
                            WHERE
                                user_id = :user_id
                                AND status <> 'EXCLUDED'
                        )
                        AND (
                            p.country_id = (
                                SELECT country_id
                                FROM preferences__country
                                WHERE user_id = :user_id
                                LIMIT 1
                            )
                            OR NOT EXISTS (
                                SELECT 1
                                FROM preferences__country
                                WHERE user_id = :user_id
                            )
                        )
                        AND (
                            p.job_title_synonym_id IN (
                                SELECT s.id
                                FROM job_title_synonym s
                                JOIN job_title t ON s.job_title_id = t.id
                                WHERE t.id IN (
                                    SELECT job_title_id
                                    FROM preferences__job_title
                                    WHERE user_id = :user_id
                                )
                            )
                            OR NOT EXISTS (
                                SELECT 1
                                FROM preferences__job_title
                                WHERE user_id = :user_id
                            )
                        )
                        AND (
                            p.employment_type_id IN (
                                SELECT employment_type_id
                                FROM preferences__employment_type
                                WHERE user_id = :user_id
                            ) OR NOT EXISTS (
                                SELECT 1
                                FROM preferences__employment_type
                                WHERE user_id = :user_id
                            )
                        )
                        AND (
                            p.work_environment_id IN (
                                SELECT work_environment_id
                                FROM preferences__work_environment
                                WHERE user_id = :user_id
                            ) OR NOT EXISTS (
                                SELECT 1
                                FROM preferences__work_environment
                                WHERE user_id = :user_id
                            )
                        )
                ), posting_cities AS (
                    SELECT DISTINCT c.id, c.name, c.latitude, c.longitude, c.country_id, c.geo_subdivision_id
                    FROM city c
                    WHERE c.id IN (
                        SELECT city_id
                        FROM candidates
                    )
                ), preferred_cities AS (
                    SELECT id, name, latitude, longitude, country_id, geo_subdivision_id
                    FROM city
                    WHERE id IN (
                        SELECT city_id
                        FROM preferences__city
                        WHERE user_id = :user_id
                    )
                ), city_distances_to_preferred AS (
                    SELECT
                        c.id,
                        ( 6371 * acos(
                            cos( radians(p.latitude) )
                            * cos( radians( c.latitude ) )
                            * cos( radians( c.longitude ) - radians(p.longitude) )
                            + sin( radians(p.latitude) )
                            * sin( radians( c.latitude ) )
                        ) ) as distance
                    FROM posting_cities c, preferred_cities p
                    WHERE c.id IS NOT NULL AND p.id IS NOT NULL AND c.latitude IS NOT NULL AND c.longitude IS NOT NULL AND p.latitude IS NOT NULL AND p.longitude IS NOT NULL
                ), near_enough_cities AS (
                    SELECT DISTINCT id
                    FROM city_distances_to_preferred
                    WHERE distance <= 80
                )

                SELECT COUNT(*)
                FROM candidates p
                WHERE
                    (
                        p.salary__maximum IS NULL
                        OR p.salary__maximum >= (
                            SELECT preferences__minimum_salary
                            FROM "user"
                            WHERE id = :user_id
                        )
                    )
                    AND (
                        p.years_of_experience IS NULL
                        OR (
                            p.years_of_experience <= (
                                SELECT preferences__maximum_years_of_experience
                                FROM "user"
                                WHERE id = :user_id
                            )
                            AND p.years_of_experience >= (
                                SELECT preferences__minimum_years_of_experience
                                FROM "user"
                                WHERE id = :user_id
                            )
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
                    AND p.id NOT IN (
                        SELECT posting_id
                        FROM application
                        WHERE
                            user_id = :user_id
                            AND status = 'EXCLUDED'
                    )
                    AND (
                        (p.city_id IS NULL AND p.geo_subdivision_id IS NULL)
                        OR p.city_id IN (
                            SELECT id
                            FROM near_enough_cities
                        )
                        OR NOT EXISTS (
                            SELECT 1
                            FROM preferences__city
                            WHERE user_id = :user_id
                        )
                        OR (
                            p.geo_subdivision_id IN (
                                SELECT gs.id
                                FROM geo_subdivision gs
                                JOIN preferences__geo_subdivision pg ON gs.id = pg.geo_subdivision_id
                                WHERE pg.user_id = :user_id
                            )
                            AND NOT EXISTS (
                                SELECT 1
                                FROM preferences__city
                                WHERE
                                    user_id = :user_id
                                    AND city_id IN (
                                        SELECT c.id
                                        FROM city c
                                        JOIN geo_subdivision gs ON c.geo_subdivision_id = gs.id
                                    )
                            )
                        )
                    )
                    AND p.last_opened_at >= :since
            """
        case PostingMatchStatus.SAVED:
            query = """
                SELECT *
                FROM posting p
                WHERE
                    p.is_open
                    AND p.id IN (
                        SELECT posting_id
                        FROM application
                        WHERE
                            user_id = :user_id
                            AND status = 'SAVED'
                    )
                    AND p.last_opened_at >= :since
                ORDER BY
                    p.last_opened_at DESC
                LIMIT :limit
                OFFSET :offset
            """
            count_query = """
                SELECT COUNT(*)
                FROM posting p
                WHERE
                    p.is_open
                    AND p.id IN (
                        SELECT posting_id
                        FROM application
                        WHERE
                            user_id = :user_id
                            AND status = 'SAVED'
                    )
                    AND p.last_opened_at >= :since
            """
        case PostingMatchStatus.EXCLUDED:
            query = """
                SELECT *
                FROM posting p
                WHERE
                    p.is_open
                    AND p.id IN (
                        SELECT posting_id
                        FROM application
                        WHERE
                            user_id = :user_id
                            AND status = 'EXCLUDED'
                    )
                    AND p.last_opened_at >= :since
                ORDER BY
                    p.last_opened_at DESC
                LIMIT :limit
                OFFSET :offset
            """
            count_query = """
                SELECT COUNT(*)
                FROM posting p
                WHERE
                    p.is_open
                    AND p.id IN (
                        SELECT posting_id
                        FROM application
                        WHERE
                            user_id = :user_id
                            AND status = 'EXCLUDED'
                    )
                    AND p.last_opened_at >= :since
            """
        case PostingMatchStatus.APPLIED:
            query = """
                SELECT *
                FROM posting p
                WHERE
                    p.is_open
                    AND p.id IN (
                        SELECT posting_id
                        FROM application
                        WHERE
                            user_id = :user_id
                            AND status NOT IN ('EXCLUDED', 'SAVED')
                    )
                    AND p.last_opened_at >= :since
                ORDER BY
                    p.last_opened_at DESC
                LIMIT :limit
                OFFSET :offset
            """
            count_query = """
                SELECT COUNT(*)
                FROM posting p
                WHERE
                    p.is_open
                    AND p.id IN (
                        SELECT posting_id
                        FROM application
                        WHERE
                            user_id = :user_id
                            AND status NOT IN ('EXCLUDED', 'SAVED')
                    )
                    AND p.last_opened_at >= :since
            """
        case _:
            raise Exception("Only ALL status is implemented in SQL version")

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
                },
            )
        ).scalar_one(),
    )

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
