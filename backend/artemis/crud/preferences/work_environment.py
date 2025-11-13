from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.common.asyncio import acache
from artemis.db.models import User as User
from artemis.db.models import WorkEnvironment as WorkEnvironmentModel
from artemis.db.models import (
    WorkEnvironmentPreference as WorkEnvironmentPreferenceModel,
)
from artemis.types.internal.crud.preferences import (
    WorkEnvironment as WorkEnvironmentSchema,
)
from artemis.types.internal.crud.preferences import WorkEnvironmentPreference


@acache()
async def list_work_environments(db: AsyncSession) -> list[WorkEnvironmentSchema]:
    return [
        WorkEnvironmentSchema(
            id=x.id,
            name=x.name,
        )
        for x in (await db.scalars(select(WorkEnvironmentModel)))
    ]


async def create_work_environment(
    db: AsyncSession, work_environment_name: str
) -> WorkEnvironmentSchema:
    db_work_environment = WorkEnvironmentModel(name=work_environment_name)

    db.add(db_work_environment)
    await db.commit()

    return WorkEnvironmentSchema(
        id=db_work_environment.id, name=db_work_environment.name
    )


async def create_work_environment_preference(
    db: AsyncSession, user_id: UUID, work_environment_id: UUID
) -> None:
    await db.execute(
        insert(WorkEnvironmentPreferenceModel)
        .values(
            user_id=user_id,
            work_environment_id=work_environment_id,
        )
        .on_conflict_do_nothing()
    )

    await db.commit()

    return None


async def get_work_environment_preferences_for_user(
    db: AsyncSession, user_id: UUID
) -> list[WorkEnvironmentPreference]:
    query_result = await db.execute(
        select(WorkEnvironmentPreferenceModel)
        .join(WorkEnvironmentModel)
        .filter(WorkEnvironmentPreferenceModel.user_id == user_id)
        .with_only_columns(
            WorkEnvironmentPreferenceModel.user_id.label("user_id"),
            WorkEnvironmentModel.name.label("work_environment_name"),
            WorkEnvironmentModel.id.label("work_environment_id"),
        )
    )

    return [
        WorkEnvironmentPreference(
            user_id=x.user_id,
            work_environment_name=x.work_environment_name,
            work_environment_id=x.work_environment_id,
        )
        for x in query_result.all()
    ]


async def delete_work_environment_preference(
    db: AsyncSession, user_id: UUID, work_environment_id: UUID
) -> None:
    await db.execute(
        delete(WorkEnvironmentPreferenceModel).filter(
            WorkEnvironmentPreferenceModel.user_id == user_id,
            WorkEnvironmentPreferenceModel.work_environment_id == work_environment_id,
        )
    )

    await db.commit()

    return None
