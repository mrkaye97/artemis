from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.common.asyncio import acache
from artemis.db.models import EmploymentType, EmploymentTypePreference
from artemis.db.models import User as User
from artemis.types.internal.crud.preferences import (
    EmploymentType as EmploymentTypeSchema,
)
from artemis.types.internal.crud.preferences import (
    EmploymentTypePreference as EmploymentTypePreferenceSchema,
)


@acache()
async def list_employment_types(db: AsyncSession) -> list[EmploymentTypeSchema]:
    return [
        EmploymentTypeSchema(
            id=x.id,
            name=x.name,
        )
        for x in (await db.scalars(select(EmploymentType)))
    ]


async def create_employment_type(
    db: AsyncSession, employment_type_name: str
) -> EmploymentTypeSchema:
    db_employment_type = EmploymentType(name=employment_type_name)

    db.add(db_employment_type)
    await db.commit()

    return EmploymentTypeSchema(id=db_employment_type.id, name=db_employment_type.name)


async def create_employment_type_preference(
    db: AsyncSession, user_id: UUID, employment_type_id: UUID
) -> None:
    await db.execute(
        insert(EmploymentTypePreference)
        .values(
            user_id=user_id,
            employment_type_id=employment_type_id,
        )
        .on_conflict_do_nothing()
    )
    await db.commit()

    return None


async def get_employment_type_preferences_for_user(
    db: AsyncSession, user_id: UUID | None
) -> list[EmploymentTypePreferenceSchema]:
    query_result = await db.execute(
        select(EmploymentTypePreference)
        .join(EmploymentType)
        .filter(EmploymentTypePreference.user_id == user_id)
        .with_only_columns(
            EmploymentTypePreference.user_id.label("user_id"),
            EmploymentType.name.label("employment_type_name"),
            EmploymentType.id.label("employment_type_id"),
        )
    )

    return [
        EmploymentTypePreferenceSchema(
            user_id=x.user_id,
            employment_type_name=x.employment_type_name,
            employment_type_id=x.employment_type_id,
        )
        for x in query_result.all()
    ]


async def delete_employment_type_preference(
    db: AsyncSession, user_id: UUID | None, employment_type_id: UUID
) -> None:
    await db.execute(
        delete(EmploymentTypePreference).filter(
            EmploymentTypePreference.user_id == user_id,
            EmploymentTypePreference.employment_type_id == employment_type_id,
        )
    )

    await db.commit()

    return None
