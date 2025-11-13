from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.common.asyncio import acache
from artemis.db.models import JobField, JobTitle, JobTitlePreference, JobTitleSynonym
from artemis.db.models import User as User
from artemis.types.internal.crud.preferences import JobField as JobFieldSchema
from artemis.types.internal.crud.preferences import JobTitle as JobTitleSchema
from artemis.types.internal.crud.preferences import (
    JobTitlePreference as JobTitlePreferenceSchema,
)
from artemis.types.internal.crud.preferences import (
    JobTitleSynonym as JobTitleSynonymSchema,
)


async def list_job_fields(db: AsyncSession) -> list[JobFieldSchema]:
    return [
        JobFieldSchema(
            id=x.id,
            name=x.name,
        )
        for x in (await db.scalars(select(JobField)))
    ]


@acache()
async def list_job_title_synonyms(db: AsyncSession) -> list[JobTitleSynonymSchema]:
    return [
        JobTitleSynonymSchema(
            id=x.id,
            name=x.name,
            job_title_id=x.job_title_id,
        )
        for x in (
            await db.scalars(
                select(JobTitleSynonym).order_by(
                    (
                        func.length(JobTitleSynonym.name)
                        - func.length(func.replace(JobTitleSynonym.name, " ", ""))
                    ).desc()
                )
            )
        )
    ]


async def create_job_title_synonym(
    db: AsyncSession, name: str, job_title_id: UUID
) -> JobTitleSynonym:
    existing_job_title_synonym = await db.scalar(
        select(JobTitleSynonym).filter(JobTitleSynonym.name == name)
    )

    if existing_job_title_synonym:
        return existing_job_title_synonym

    db_job_title_synonym = JobTitleSynonym(
        name=name,
        job_title_id=job_title_id,
    )

    db.add(db_job_title_synonym)
    await db.commit()

    return db_job_title_synonym


async def create_job_title(db: AsyncSession, name: str, job_field_id: UUID) -> JobTitle:
    existing_job_title = await db.scalar(select(JobTitle).filter(JobTitle.name == ""))

    if existing_job_title:
        return existing_job_title

    db_job_title = JobTitle(
        name=name,
        job_field_id=job_field_id,
    )

    db.add(db_job_title)
    await db.commit()

    db_job_title_synonym = JobTitleSynonym(
        name=name,
        job_title_id=db_job_title.id,
    )

    db.add(db_job_title_synonym)
    await db.commit()

    return db_job_title


def validate_job_title(db_job_title: JobTitle) -> JobTitleSchema:
    return JobTitleSchema(
        id=db_job_title.id,
        name=db_job_title.name,
        job_field_id=db_job_title.job_field_id,
    )


async def list_job_titles(db: AsyncSession) -> list[JobTitleSchema]:
    return [validate_job_title(x) for x in (await db.scalars(select(JobTitle)))]


async def create_job_title_preference(
    db: AsyncSession, user_id: UUID, job_title_id: UUID
) -> None:
    await db.execute(
        insert(JobTitlePreference)
        .values(user_id=user_id, job_title_id=job_title_id)
        .on_conflict_do_nothing()
    )
    await db.commit()

    return None


async def get_job_title_preferences_for_user(
    db: AsyncSession, user_id: UUID
) -> list[JobTitlePreferenceSchema]:
    query_result = await db.execute(
        select(JobTitlePreference)
        .join(JobTitle)
        .filter(JobTitlePreference.user_id == user_id)
        .with_only_columns(
            JobTitlePreference.user_id.label("user_id"),
            JobTitle.name.label("job_title_name"),
            JobTitle.id.label("job_title_id"),
        )
    )

    return [
        JobTitlePreferenceSchema(
            user_id=x.user_id,
            job_title_name=x.job_title_name,
            job_title_id=x.job_title_id,
        )
        for x in query_result.all()
    ]


async def delete_job_title_preference(
    db: AsyncSession, user_id: UUID, job_title_id: UUID
) -> None:
    await db.execute(
        delete(JobTitlePreference).filter(
            JobTitlePreference.user_id == user_id,
            JobTitlePreference.job_title_id == job_title_id,
        )
    )
    await db.commit()

    return None
