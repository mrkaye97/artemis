"""
Look for the correct job boards of companies whose current one is broken, by
searching their websites for links to job boards. Prints proposals as CSV and
doesn't change the database.

    python -m artemis.commands.find_job_boards 50
"""

import asyncio
import csv
import re
import sys
from typing import Type
from urllib.parse import unquote, urljoin

import aiohttp
from bs4 import BeautifulSoup
from sqlalchemy import func, select

from artemis.common.asyncio import gather_max_concurrency
from artemis.db.database import SessionManager
from artemis.db.models import Company
from artemis.services.ats import ATS, Ashby, Greenhouse, Lever

MAX_PAGES_PER_COMPANY = 15
MAX_PAGE_BYTES = 2_000_000

BOARD_TOKEN_REGEXES: dict[Type[ATS], str] = {
    Greenhouse: r"greenhouse\.io/(?:v1/boards/|embed/job_board(?:/js)?\?for=|embed/job_app\?for=)?([\w-]+)",
    Lever: r"(?:jobs|api)\.lever\.co/(?:v0/postings/)?([\w.-]+)",
    Ashby: r"(?:jobs|api)\.ashbyhq\.com/(?:posting-api/job-board/)?([\w.%-]+)",
}
URL_PARTS_THAT_ARE_NOT_TOKENS = {"embed", "v0", "v1", "posting-api", "api"}


async def fetch_page(session: aiohttp.ClientSession, url: str) -> tuple[str, str]:
    try:
        async with session.get(url) as response:
            if response.status != 200:
                return "", ""

            content = await response.content.read(MAX_PAGE_BYTES)
            return str(response.url), content.decode("utf-8", errors="ignore")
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


def find_api_urls(html: str) -> set[str]:
    unescaped_html = html.replace("\\/", "/").replace("&amp;", "&")

    return {
        ats.get_api_url_constructor().format(unquote(token))
        for ats, regex in BOARD_TOKEN_REGEXES.items()
        for token in re.findall(regex, unescaped_html)
        if token not in URL_PARTS_THAT_ARE_NOT_TOKENS
    }


async def has_jobs(session: aiohttp.ClientSession, api_url: str) -> bool:
    try:
        async with session.get(api_url) as response:
            if response.status != 200:
                return False

            body = await response.json()
            return bool(body if isinstance(body, list) else body.get("jobs"))
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
        return False


async def find_working_api_urls(site_url: str) -> list[str]:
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

            working_api_urls = [
                api_url
                for api_url in find_api_urls(f"{final_url} {html}")
                if await has_jobs(session, api_url)
            ]

            if working_api_urls:
                return working_api_urls

            urls.extend(find_job_page_links(final_url, html))

    return []


async def main(limit: int) -> None:
    async with SessionManager() as db:
        companies = (
            await db.execute(
                select(Company.name, Company.site_url, Company.ats_api_url)
                .where(Company.ats_is_incorrect)
                .order_by(func.md5(Company.site_url))
                .limit(limit)
            )
        ).all()

    results = await gather_max_concurrency(
        *[find_working_api_urls(company.site_url) for company in companies],
        max_concurrency=20,
    )

    writer = csv.writer(sys.stdout)
    writer.writerow(["name", "site_url", "broken_ats_api_url", "proposed_ats_api_urls"])

    for company, api_urls in zip(companies, results):
        writer.writerow([*company, " ".join(api_urls)])


if __name__ == "__main__":
    asyncio.run(main(limit=int(sys.argv[1])))
