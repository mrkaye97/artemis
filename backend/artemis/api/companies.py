from uuid import UUID

from fastapi import APIRouter, HTTPException

from artemis.common.dependencies import MaybeUser, Session, User
from artemis.crud import companies as c
from artemis.services.company_ingestion import ingest_company
from artemis.types.client.response import Company
from artemis.types.internal.crud.companies import RawCompanyToIngest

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
    user: MaybeUser,
    db: Session,
) -> Company:
    db_company = await c.get_company(db, id=id)

    if db_company is None:
        raise HTTPException(status_code=404, detail="Company not found")

    return db_company


@router.post("/companies")
async def create_company(
    raw_company: RawCompanyToIngest,
    _: User,
    db: Session,
) -> UUID:
    company = await ingest_company(db=db, raw_company=raw_company)

    return company.id
