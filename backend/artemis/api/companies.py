from uuid import UUID

from fastapi import APIRouter, HTTPException

from artemis.common.dependencies import Session, User
from artemis.crud import companies as c
from artemis.types.client.response import Company

router = APIRouter(prefix="/api")


@router.get("/companies")
async def list_companies(
    _: User,
    db: Session,
    skip: int = 0,
    limit: int | None = None,
    search: str | None = None,
) -> list[Company]:
    return await c.get_companies(db=db, skip=skip, limit=limit, search=search)


@router.get("/companies/{id}")
async def get_company(
    id: UUID,
    _: User,
    db: Session,
) -> Company:
    db_company = await c.get_company(db, id=id)

    if db_company is None:
        raise HTTPException(status_code=404, detail="Company not found")

    return db_company
