from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.db import models
from artemis.types.internal.crud.applications import Application
from artemis.types.internal.crud.postings import Posting


async def list_application_status_by_posting_id(
    db: AsyncSession, user_id: UUID, posting_ids: list[UUID]
) -> dict[UUID, models.ApplicationStatus]:
    applications = await list_applications(
        db=db, user_id=user_id, posting_ids=posting_ids
    )

    return {app.posting_id: app.status for app in applications}


async def list_applications(
    db: AsyncSession, user_id: UUID, posting_ids: list[UUID] | None = None
) -> list[Application]:
    base = select(models.Application).filter(
        models.Application.user_id == user_id,
    )

    if posting_ids:
        base = base.filter(models.Application.posting_id.in_(posting_ids))

    return [
        Application(
            posting_id=x.posting_id,
            user_id=x.user_id,
            status=x.status,
            created_at=x.created_at,
            updated_at=x.updated_at,
        )
        for x in (await db.scalars(base))
    ]


async def create_application(
    db: AsyncSession,
    user_id: UUID,
    posting: Posting,
    status: models.ApplicationStatus,
) -> None:
    await db.execute(
        insert(models.Application)
        .values(
            user_id=user_id,
            posting_id=posting.id,
            status=status,
            posting_is_open=posting.is_open,
            posting_last_opened_at=posting.last_opened_at,
        )
        .on_conflict_do_update(
            index_elements=[
                "user_id",
                "posting_id",
                "posting_is_open",
                "posting_last_opened_at",
            ],
            set_=dict(status=status),
        )
    )
    await db.commit()


async def delete_application(db: AsyncSession, posting_id: UUID, user_id: UUID) -> None:
    await db.execute(
        delete(models.Application).filter(
            models.Application.posting_id == posting_id,
            models.Application.user_id == user_id,
        )
    )
    await db.commit()
