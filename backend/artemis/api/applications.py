from uuid import UUID

from fastapi import APIRouter, HTTPException

from artemis.common.dependencies import Session, User
from artemis.crud.applications import (
    create_application,
    delete_application,
    list_applications,
)
from artemis.crud.postings import get_posting
from artemis.types.client.request import ApplicationPost
from artemis.types.client.response import Application

router = APIRouter(prefix="/api")


@router.get("/applications")
async def get__applications(
    db: Session,
    user: User,
) -> list[Application]:
    return await list_applications(
        db,
        user.id,
    )


@router.post("/applications")
async def post__application(
    application: ApplicationPost,
    db: Session,
    user: User,
) -> bool:
    posting = await get_posting(db, application.posting_id)

    if not posting:
        raise HTTPException(status_code=404, detail="Posting does not exist")

    await create_application(
        db,
        user_id=user.id,
        posting=posting,
        status=application.status,
    )

    return True


@router.delete("/applications/{posting_id}")
async def delete__application(
    posting_id: UUID,
    db: Session,
    user: User,
) -> bool:
    await delete_application(db, posting_id=posting_id, user_id=user.id)

    return True
