from datetime import datetime
from typing import Protocol, cast
from uuid import UUID

from sqlalchemy import Select, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.crud.preferences.companies import get_company_preference
from artemis.db import models
from artemis.db.models import ATS
from artemis.types.client.response import Company
from artemis.types.internal.crud.companies import (
    CompanyCreate,
    CompanyDoNotUseOnFrontEnd,
    CompanyUpdate,
)


class CompanyQueryResult(Protocol):
    id: UUID
    name: str
    site_url: str
    description: str | None
    city_name: str
    geo_subdivision_name: str
    country_name: str
    ats_api_url: str
    board_url: str
    ats_name: ATS
    ats_is_incorrect: bool
    created_at: datetime
    updated_at: datetime
    favicon_external_key: str | None
    last_ats_extraction_response_content_hash: str | None


def build_company_query() -> Select[tuple[CompanyQueryResult]]:
    return select(models.Company).with_only_columns(
        models.Company.id.label("id"),
        models.Company.name.label("name"),
        models.Company.site_url.label("site_url"),
        models.Company.description.label("description"),
        models.Company.ats_api_url.label("ats_api_url"),
        models.Company.board_url.label("board_url"),
        models.Company.ats_name.label("ats_name"),
        models.Company.ats_is_incorrect.label("ats_is_incorrect"),
        models.Company.created_at,
        models.Company.updated_at,
        models.Company.favicon_external_key,
        models.Company.last_ats_extraction_response_content_hash,
    )


def validate_company(
    db_company: CompanyQueryResult,
    preference: models.PreferenceFavoriteIgnore | None = None,
) -> Company:
    is_favorite = (
        preference is not None
        and preference == models.PreferenceFavoriteIgnore.FAVORITED
    )
    is_ignored = (
        preference is not None
        and preference == models.PreferenceFavoriteIgnore.EXCLUDED
    )

    return Company(
        id=db_company.id,
        name=db_company.name,
        site_url=db_company.site_url,
        description=db_company.description,
        is_favorite=is_favorite,
        is_ignored=is_ignored,
        favicon_external_key=db_company.favicon_external_key,
    )


def validate_backend_only_company(
    db_company: models.Company,
) -> CompanyDoNotUseOnFrontEnd:
    return CompanyDoNotUseOnFrontEnd(
        name=db_company.name,
        ats_name=db_company.ats_name,
        site_url=db_company.site_url,
        ats_api_url=db_company.ats_api_url,
        board_url=db_company.board_url,
        last_ats_extraction_response_content_hash=db_company.last_ats_extraction_response_content_hash,
        id=db_company.id,
        description=db_company.description,
    )


async def get_company_for_backend_use_only(
    db: AsyncSession, company_id: UUID
) -> CompanyDoNotUseOnFrontEnd:
    query_result = (
        await db.execute(select(models.Company).filter(models.Company.id == company_id))
    ).scalar_one()

    return validate_backend_only_company(query_result)


async def list_companies_for_backend_use_only(
    db: AsyncSession, company_ids: list[UUID] | None = None
) -> list[CompanyDoNotUseOnFrontEnd]:
    query = select(models.Company)

    if company_ids:
        query = query.filter(models.Company.id.in_(company_ids))

    query_result = await db.scalars(query)

    return [validate_backend_only_company(q) for q in query_result]


async def get_company(
    db: AsyncSession, id: UUID, user_id: UUID | None = None
) -> Company | None:
    base = build_company_query()

    query = base.filter(models.Company.id == id)

    db_company = (await db.execute(query)).first()

    if not db_company:
        return None

    if not user_id:
        return validate_company(db_company)

    preference = await get_company_preference(db, user_id=user_id, company_id=id)

    return validate_company(db_company, preference.status if preference else None)


async def get_company_by_ats_api_url(
    db: AsyncSession, ats_api_url: str
) -> CompanyDoNotUseOnFrontEnd | None:
    base = build_company_query()

    query = base.filter(models.Company.ats_api_url == ats_api_url)

    db_company = (await db.execute(query)).first()

    if not db_company:
        return None

    return validate_backend_only_company(cast(models.Company, db_company))


async def get_companies(
    db: AsyncSession,
    ids: list[UUID] | None = None,
    skip: int = 0,
    limit: int | None = None,
    search: str | None = None,
) -> list[Company]:
    base = build_company_query()

    if search:
        base = base.filter(models.Company.name.ilike(f"%{search}%"))

    if ids:
        base = base.where(models.Company.id.in_(ids))

    query = base.order_by(func.lower(models.Company.name)).offset(skip).limit(limit)
    result = await db.execute(query)

    return [validate_company(record) for record in result.all()]


async def create_company(
    db: AsyncSession, company: CompanyCreate
) -> CompanyDoNotUseOnFrontEnd:
    db_company = models.Company(
        name=company.name,
        ats_api_url=company.ats_api_url,
        ats_name=company.ats_name.name,
        site_url=company.site_url,
        description=company.description,
        board_url=company.board_url,
        favicon_external_key=company.favicon_external_key,
    )

    db.add(db_company)
    await db.commit()

    return validate_backend_only_company(db_company)


async def set_last_extraction_result_hash(
    db: AsyncSession, company_id: UUID, hash: str
) -> None:
    await update_company(
        db,
        company_id=company_id,
        updates=CompanyUpdate(
            last_ats_extraction_response_content_hash=hash,
        ),
    )


async def update_company(
    db: AsyncSession, company_id: UUID, updates: CompanyUpdate
) -> CompanyDoNotUseOnFrontEnd:
    _updates = updates.model_dump(exclude_unset=True)

    await db.execute(
        update(models.Company)
        .filter(models.Company.id == company_id)
        .values(**_updates)
    )

    await db.commit()

    return await get_company_for_backend_use_only(db, company_id=company_id)
