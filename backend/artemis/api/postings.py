from datetime import datetime, timedelta, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException

from artemis.common.dependencies import MaybeUser, Session
from artemis.crud import companies as c
from artemis.crud import postings as p
from artemis.types.client.request import PostingPostedAtFilterOption
from artemis.types.client.response import CustomResponseMessage, PostingResponse
from artemis.types.internal.crud.postings import (
    PostingMatchStatus as PostingMatchStatus,
)
from artemis.worker.main import create_pgqueuer

router = APIRouter(prefix="/api")


def match_posting_posted_at_filter_option(
    option: PostingPostedAtFilterOption,
) -> datetime:
    match option:
        case PostingPostedAtFilterOption.all:
            return datetime(1970, 1, 1, tzinfo=timezone.utc)
        case PostingPostedAtFilterOption.one_month:
            return datetime.now(tz=timezone.utc) - timedelta(days=30)
        case PostingPostedAtFilterOption.one_week:
            return datetime.now(tz=timezone.utc) - timedelta(days=7)
        case PostingPostedAtFilterOption.two_days:
            return datetime.now(tz=timezone.utc) - timedelta(days=2)
        case PostingPostedAtFilterOption.one_day:
            return datetime.now(tz=timezone.utc) - timedelta(days=1)
        case _:
            raise ValueError(f"Invalid option: {option}")


@router.get(
    "/postings",
    responses={404: {"model": CustomResponseMessage}},
)
async def list_postings(
    user: MaybeUser,
    db: Session,
    query_type: Literal["single_company", "matched"],
    since: PostingPostedAtFilterOption,
    limit: int,
    skip: int,
    include: PostingMatchStatus = PostingMatchStatus.ALL,
    company_id: UUID | None = None,
) -> PostingResponse:
    since_ts = match_posting_posted_at_filter_option(since)
    user_id = user.id if user else None

    match query_type:
        case "matched":
            if company_id:
                raise HTTPException(
                    status_code=400,
                    detail="company_id should not be provided for matched query_type",
                )

            if not user_id:
                raise HTTPException(
                    status_code=401,
                    detail="Authentication required for matched postings",
                )

            return await p.get_posting_matches(
                db,
                user_id=user_id,
                limit=limit,
                offset=skip,
                status=include,
                since=since_ts,
            )
        case "single_company":
            if not company_id:
                raise HTTPException(
                    status_code=400,
                    detail="company_id is required for single_company query_type",
                )

            return await p.get_single_company_postings(
                db,
                user_id=user_id,
                limit=limit,
                offset=skip,
                company_id=company_id,
                since=since_ts,
            )


@router.get("/postings/{id}")
async def get_posting(
    user: MaybeUser,
    db: Session,
    id: UUID,
) -> PostingResponse:
    posting = await p.get_unvalidated_posting(db, posting_id=id)
    company = await c.get_company(db, posting.company_id)
    user_id = user.id if user else None

    if not company:
        raise Exception("Company not found")

    pwc = await p.populate_posting_metadata(db, user_id, postings=[posting])

    if not pwc:
        raise Exception("Posting not found after metadata population")

    return PostingResponse(postings=pwc, total=1)


@router.post("/postings/ingest")
async def run_posting_ingestion_job() -> list[int]:
    _, q = await create_pgqueuer()

    return await q.enqueue("dispatch_posting_ingestion", None)
