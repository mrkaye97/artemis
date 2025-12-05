from uuid import UUID

import aiohttp
import instructor
from bs4 import BeautifulSoup
from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.common.core import strip_scheme
from artemis.config import settings
from artemis.crud.companies import (
    create_company,
    get_company_by_ats_api_url,
    update_company,
)
from artemis.etl.posting_collection import extract_postings_from_ats
from artemis.services.ats import infer_ats_from_name
from artemis.services.s3 import S3Service
from artemis.telemetry.logging.logger import logger
from artemis.types.internal.crud.companies import (
    CompanyCreate,
    CompanyDoNotUseOnFrontEnd,
    CompanyUpdate,
    RawCompanyToIngest,
)
from artemis.types.internal.posting_parsing import JobPosting
from artemis.worker.main import ingest_postings

openai_client = instructor.patch(
    AsyncOpenAI(api_key=settings.openai_api_key.get_secret_value())
)


def _format_posting(html: str, index: int) -> str:
    content = BeautifulSoup(html, "html.parser").get_text("\n")
    return f"""
        Posting #{index}:

        ```
        {content}
        ```
    """


async def create_company_description(
    name: str, postings: list[JobPosting]
) -> str | None:
    if not settings.llm_parsing_enabled:
        return None

    posting_contents = "\n".join(
        [
            _format_posting(posting.content__html, ix)
            for ix, posting in enumerate(postings)
            if posting.content__html
        ]
    )

    try:
        completion = await openai_client.chat.completions.create(
            model="gpt-5-nano",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": f"""
                                You're an expert on {name} and your job is to write a useful, informative, interesting, and approachable description of {name} to help job seekers understand what they do, learn more about them, and decide if they're interested in applying to a role there. Your task is that you will be given a couple of example job postings at {name}, and you should write a description of {name} (what they do, what their mission is, what their values are, etc.) that is engaging and helpful.

                                You must follow the following instructions:

                                1. It should not sound like a sales pitch for {name}, and the tone should be neutral and informative.
                                2. This description will be shown directly to job seekers on our website, which is a third-party job board that helps job hunters find relevant jobs to them with no promotional content, spam, etc.
                                3. You're an expert, so your tone should be definitive and confident.
                                4. The description should be brief (think 100-200 words) and to the point, and it must only be a single paragraph.
                                5. Don't write any random tidbits or trivia - that's not the point of these descriptions.
                                6. You shouldn't use terms like "is an innovative company focused on X" or anything - if you want to say something like that, just say "Foobar is focused on X".
                                7. To reiterate, you should NOT say something like "Klaviyo is a company focused on email marketing ..." - Just say "Klaviyo is an email marketing platform ...".
                                8. Please use language like "focused on" sparingly. It's very formal and sounds very consulting-y.
                                9. Your description must be in English.

                                Here is an example of a good company description for Klaviyo, as an example:

                                ```
                                Klaviyo is a marketing automation platform helping creators own their destiny. Klaviyo provides a suite of tools, ranging from email, SMS, customer data platform, and more to help businesses grow by making it easy for them to engage with their customers, drive engagement, and drive sales. Klaviyo is trusted by over 100,000 brands, from mom and pop shops to larger names like Patagonia and Marine Layer, to help them grow their businesses and connect with their customers.
                                ```

                                Here's another:

                                ```
                                Strava is a social media fitness app used by millions of athletes around the world to track their workouts, connect with friends, and compete in challenges. Strava's mission is to build the most engaged community of athletes in the world, and they do this by providing a platform that allows athletes to track their workouts, share their progress, and connect with other athletes. Strava is used by athletes of all levels, from beginners to professionals, and is known for its engaging challenges, leaderboards, and social features that make it easy for athletes to connect with each other and stay motivated.
                                ```

                                To help you, here are a few job postings from the company's website that you can use to get a sense of what the company does:

                                ```
                                {posting_contents}
                                ```
                            """,
                        },
                    ],
                },
            ],
        )

        description = completion.choices[0].message.content

        return description.strip() if description else None
    except Exception:
        logger.exception(f"Error generating company description for {name}")
        return ""


async def get_favicon(site_url: str) -> bytes | None:
    async with aiohttp.ClientSession() as http_session:
        try:
            response = await http_session.get(
                f"https://logo.clearbit.com/{strip_scheme(site_url)}",
                timeout=aiohttp.ClientTimeout(total=60),
            )
        except Exception:
            return None

        if not response.ok:
            return None

        return await response.read()


ObjectKey = str


async def upload_favicon_to_s3(content: bytes, company_id: UUID) -> ObjectKey:
    s3 = S3Service()
    key = f"favicons/{company_id}.png"

    await s3.stream_object(
        content,
        key,
    )

    return key


async def ingest_company(
    db: AsyncSession, raw_company: RawCompanyToIngest
) -> CompanyDoNotUseOnFrontEnd:
    ats_cls = infer_ats_from_name(ats_name=raw_company.ats_name.value)

    if not ats_cls:
        raise ValueError(
            f"Could not infer ATS from {raw_company.ats_name} for {raw_company.name}"
        )

    ats = ats_cls(api_url=raw_company.ats_api_url)

    existing_company = await get_company_by_ats_api_url(
        db=db, ats_api_url=raw_company.ats_api_url
    )

    if existing_company:
        return existing_company

    postings = await ats.collect_postings()

    description = raw_company.description

    if not description:
        description = await create_company_description(
            name=raw_company.name, postings=postings
        )

    company = await create_company(
        db=db,
        company=CompanyCreate(
            name=raw_company.name,
            ats_name=raw_company.ats_name,
            site_url=raw_company.site_url,
            ats_api_url=raw_company.ats_api_url,
            board_url=raw_company.board_url,
            description=description,
        ),
    )

    favicon = await get_favicon(raw_company.site_url)

    if not favicon:
        return company

    favicon_external_key = await upload_favicon_to_s3(
        content=favicon,
        company_id=company.id,
    )

    company = await update_company(
        db=db,
        company_id=company.id,
        updates=CompanyUpdate(
            favicon_external_key=favicon_external_key,
        ),
    )

    extraction_results = await extract_postings_from_ats(company=company)

    if not extraction_results:
        return company

    await ingest_postings(
        company_id=extraction_results.company_id,
        parsed_postings=extraction_results.postings,
        result_hash=extraction_results.result_hash,
    )

    return company
