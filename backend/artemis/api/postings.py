from datetime import datetime, timedelta, timezone
from typing import Union
from uuid import UUID

from fastapi import APIRouter, Body

from artemis.common.dependencies import Session, User
from artemis.crud import companies as c
from artemis.crud import postings as p
from artemis.types.client.request import (
    MatchedPostingsPost,
    PostingPostedAtFilterOption,
    SingleCompanyPostingsPost,
)
from artemis.types.client.response import CustomResponseMessage, PostingResponse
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


@router.post(
    "/postings",
    responses={404: {"model": CustomResponseMessage}},
)
async def list_postings(
    user: User,
    db: Session,
    body: Union[
        MatchedPostingsPost,
        SingleCompanyPostingsPost,
    ] = Body(..., discriminator="query_type"),
) -> PostingResponse:
    since = match_posting_posted_at_filter_option(body.since)

    match body.query_type:
        case "matched":
            assert isinstance(body, MatchedPostingsPost)
            return await p.get_posting_matches(
                db,
                user_id=user.id,
                limit=body.limit,
                offset=body.skip,
                status=body.include,
                since=since,
                sort_by=body.sort_by,
            )
        case "single_company":
            assert isinstance(body, SingleCompanyPostingsPost)
            return await p.get_single_company_postings(
                db,
                user_id=user.id,
                limit=body.limit,
                offset=body.skip,
                company_id=body.company_id,
                since=since,
            )


@router.get("/postings/{id}")
async def get_posting(
    user: User,
    db: Session,
    id: UUID,
) -> PostingResponse:
    posting = await p.get_unvalidated_posting(db, posting_id=id)
    company = await c.get_company(db, posting.company_id)

    if not company:
        raise Exception("Company not found")

    pwc = await p.populate_posting_metadata(db, user.id, postings=[posting])

    if not pwc:
        raise Exception("Posting not found after metadata population")

    return PostingResponse(postings=pwc, total=1)


@router.post("/postings/ingest")
async def run_posting_ingestion_job() -> list[int]:
    _, q = await create_pgqueuer()

    return await q.enqueue("dispatch_posting_ingestion", None)
