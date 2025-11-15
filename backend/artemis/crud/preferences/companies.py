from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.db.models import Company
from artemis.db.models import CompanyPreference as UserCompanyPreference
from artemis.db.models import PreferenceFavoriteIgnore
from artemis.types.internal.crud.preferences import CompanyPreference


async def get_all_company_preferences_for_user(
    db: AsyncSession, user_id: UUID | None
) -> list[CompanyPreference]:
    result = await db.execute(
        select(
            Company.name.label("name"),
            UserCompanyPreference.status.label("status"),
            UserCompanyPreference.user_id.label("user_id"),
            UserCompanyPreference.company_id.label("company_id"),
            Company.favicon_external_key.label("favicon_external_key"),
        )
        .join(UserCompanyPreference)
        .filter(UserCompanyPreference.user_id == user_id)
    )

    return [
        CompanyPreference(
            user_id=row.user_id,
            company_id=row.company_id,
            status=row.status,
            company_name=row.name,
            favicon_external_key=row.favicon_external_key,
        )
        for row in result.all()
    ]


async def get_company_preference(
    db: AsyncSession, user_id: UUID, company_id: UUID
) -> CompanyPreference | None:
    query_result = (
        await db.execute(
            select(
                UserCompanyPreference.company_id.label("company_id"),
                UserCompanyPreference.status.label("status"),
                UserCompanyPreference.user_id.label("user_id"),
                Company.name.label("company_name"),
                Company.favicon_external_key.label("favicon_external_key"),
            )
            .join(Company)
            .filter(
                UserCompanyPreference.user_id == user_id,
                UserCompanyPreference.company_id == company_id,
            )
        )
    ).first()

    if not query_result:
        return None

    return CompanyPreference(
        company_id=query_result.company_id,
        status=query_result.status,
        user_id=query_result.user_id,
        company_name=query_result.company_name,
        favicon_external_key=query_result.favicon_external_key,
    )


async def create_company_preference(
    db: AsyncSession,
    user_id: UUID,
    company_id: UUID,
    status: PreferenceFavoriteIgnore,
) -> CompanyPreference | None:
    upsert_stmt = (
        insert(UserCompanyPreference)
        .values(
            user_id=user_id,
            company_id=company_id,
            status=status,
        )
        .on_conflict_do_update(
            index_elements=["user_id", "company_id"],
            set_=dict(status=status),
        )
    )

    await db.execute(upsert_stmt)
    await db.commit()

    return await get_company_preference(
        db,
        user_id=user_id,
        company_id=company_id,
    )


async def delete_company_preference(
    db: AsyncSession, user_id: UUID, company_id: UUID
) -> None:
    await db.execute(
        delete(UserCompanyPreference).filter(
            UserCompanyPreference.user_id == user_id,
            UserCompanyPreference.company_id == company_id,
        )
    )
    await db.commit()

    return None
