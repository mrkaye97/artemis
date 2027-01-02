import asyncio
import re
from dataclasses import dataclass
from typing import Type
from urllib.parse import unquote, urljoin
from uuid import UUID

import aiohttp
from bs4 import BeautifulSoup
from sqlalchemy import func, or_, select

from artemis.common.asyncio import gather_max_concurrency
from artemis.crud.companies import update_company
from artemis.db.database import SessionManager
from artemis.db.models import ATS as DBATS
from artemis.db.models import Company
from artemis.services.ats import ATS, Ashby, Greenhouse, Lever
from artemis.telemetry.logging.logger import logger
from artemis.types.internal.crud.companies import CompanyUpdate

MAX_PAGES_PER_COMPANY = 15

BOARD_TOKEN_REGEXES: dict[Type[ATS], str] = {
    Greenhouse: r"greenhouse\.io/(?:v1/boards/|embed/job_board(?:/js)?\?for=|embed/job_app\?for=)?([\w-]+)",
    Lever: r"(?:jobs|api)\.lever\.co/(?:v0/postings/)?([\w.-]+)",
    Ashby: r"(?:jobs|api)\.ashbyhq\.com/(?:posting-api/job-board/)?([\w.%-]+)",
}
URL_PARTS_THAT_ARE_NOT_TOKENS = {"embed", "v0", "v1", "posting-api", "api"}


@dataclass(frozen=True)
class JobBoard:
    ats_name: DBATS
    api_url: str
    board_url: str


def create_job_board(ats: Type[ATS], token: str) -> JobBoard | None:
    api_url = ats.get_api_url_constructor().format(token)
    ats_instance = ats(api_url=api_url)
    board_url = ats_instance.create_board_url_from_ats_api_url(api_url)

    if not board_url:
        return None

    return JobBoard(ats_name=ats_instance.ats, api_url=api_url, board_url=board_url)


async def fetch_page(session: aiohttp.ClientSession, url: str) -> tuple[str, str]:
    try:
        async with session.get(url) as response:
            if response.status != 200 or response.content_type != "text/html":
                return "", ""

            return str(response.url), await response.text(errors="ignore")
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
        return "", ""


def find_job_page_links(page_url: str, html: str) -> list[str]:
    return [
        urljoin(page_url, str(link["href"])).split("#")[0]
        for link in BeautifulSoup(html, "html.parser").find_all("a", href=True)
        if re.search(
            r"career|job|join|opening|position|role|hiring|work-with",
            f"{link['href']} {link.get_text()}",
            re.IGNORECASE,
        )
    ]


def find_linked_job_boards(html: str) -> list[JobBoard]:
    unescaped_html = html.replace("\\/", "/").replace("&amp;", "&")

    job_boards = [
        create_job_board(ats, unquote(token))
        for ats, regex in BOARD_TOKEN_REGEXES.items()
        for token in re.findall(regex, unescaped_html)
        if token not in URL_PARTS_THAT_ARE_NOT_TOKENS
    ]

    ## Sites often link to the same board with different capitalization
    return list(
        {board.api_url.lower(): board for board in job_boards if board}.values()
    )


async def has_jobs(session: aiohttp.ClientSession, api_url: str) -> bool:
    try:
        async with session.get(api_url) as response:
            if response.status != 200:
                return False

            body = await response.json()
            return bool(body if isinstance(body, list) else body.get("jobs"))
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
        return False


async def find_working_job_boards(site_url: str) -> list[JobBoard]:
    async with aiohttp.ClientSession(
        timeout=aiohttp.ClientTimeout(total=15),
        headers={"User-Agent": "Mozilla/5.0 (compatible; job-board-finder)"},
        max_line_size=32_768,
        max_field_size=32_768,
    ) as session:
        urls = [f"{site_url}/careers", site_url, f"{site_url}/jobs"]
        visited: set[str] = set()

        while urls and len(visited) < MAX_PAGES_PER_COMPANY:
            url = urls.pop(0)

            if url in visited:
                continue

            visited.add(url)
            final_url, html = await fetch_page(session, url)

            working_job_boards = [
                job_board
                for job_board in find_linked_job_boards(f"{final_url} {html}")
                if await has_jobs(session, job_board.api_url)
            ]

            if working_job_boards:
                return working_job_boards

            urls.extend(find_job_page_links(final_url, html))

    return []


async def repair_job_board(
    company_id: UUID, site_url: str, broken_ats_api_url: str
) -> bool:
    job_boards = await find_working_job_boards(site_url)

    if len(job_boards) != 1:
        return False

    job_board = job_boards[0]

    async with SessionManager() as db:
        other_company_with_same_board = await db.scalar(
            select(Company.name)
            .where(
                Company.id != company_id,
                or_(
                    func.lower(Company.ats_api_url) == job_board.api_url.lower(),
                    func.lower(Company.board_url) == job_board.board_url.lower(),
                ),
            )
            .limit(1)
        )

        if other_company_with_same_board:
            logger.info(
                f"Not using {job_board.api_url} for company {company_id}: it belongs to {other_company_with_same_board}"
            )
            return False

        await update_company(
            db,
            company_id=company_id,
            updates=CompanyUpdate(
                ats_name=job_board.ats_name,
                ats_api_url=job_board.api_url,
                board_url=job_board.board_url,
                ats_is_incorrect=False,
            ),
        )

    logger.info(
        f"Changed job board of company {company_id} from {broken_ats_api_url} to {job_board.api_url}"
    )

    return True


async def try_repair_job_board(
    company_id: UUID, site_url: str, broken_ats_api_url: str
) -> bool:
    try:
        return await repair_job_board(company_id, site_url, broken_ats_api_url)
    except Exception:
        logger.exception(f"Failed to look for the job board of company {company_id}")
        return False


async def repair_broken_job_boards() -> None:
    async with SessionManager() as db:
        companies = (
            await db.execute(
                select(Company.id, Company.site_url, Company.ats_api_url).where(
                    Company.ats_is_incorrect
                )
            )
        ).all()

    results = await gather_max_concurrency(
        *[try_repair_job_board(*company) for company in companies],
        max_concurrency=10,
    )

    logger.info(f"Repaired {sum(results)} of {len(companies)} broken job boards")
