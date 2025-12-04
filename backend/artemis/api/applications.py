from uuid import UUID

from fastapi import APIRouter, HTTPException

from artemis.common.dependencies import Session, User
from artemis.crud.applications import create_application, delete_application
from artemis.crud.postings import (
    OrderByColumn,
    OrderByDirection,
    get_posting,
    list_applications_with_posting_details,
)
from artemis.db.models import ApplicationStatus
from artemis.types.client.request import ApplicationPost
from artemis.types.client.response import ApplicationPostingTuple

router = APIRouter(prefix="/api")


@router.get("/applications")
async def get__applications(
    db: Session,
    user: User,
    status: ApplicationStatus | None = None,
    order_by_column: OrderByColumn = OrderByColumn.UPDATED_AT,
    order_by_direction: OrderByDirection = OrderByDirection.DESC,
) -> list[ApplicationPostingTuple]:
    return await list_applications_with_posting_details(
        db,
        user_id=user.id,
        statuses=[status] if status else None,
        order_by_column=order_by_column,
        order_by_direction=order_by_direction,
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
