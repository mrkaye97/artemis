import json
from uuid import UUID

from anthropic import AnthropicError
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.common.core import create_md5_hash
from artemis.crud.cities import read_country_by_name
from artemis.crud.preferences.employment_type import list_employment_types
from artemis.crud.preferences.job_title import list_job_title_synonyms
from artemis.crud.preferences.work_environment import list_work_environments
from artemis.services.location import infer_location
from artemis.services.posting_parsing.core import parse_job_title
from artemis.services.posting_parsing.employment_type import parse_employment_type
from artemis.services.posting_parsing.salary import parse_salary
from artemis.services.posting_parsing.work_environment import parse_work_environment
from artemis.services.posting_parsing.years_of_experience import (
    parse_years_of_experience,
)
from artemis.telemetry.logging.logger import logger
from artemis.types.internal.crud.companies import CompanyDoNotUseOnFrontEnd
from artemis.types.internal.crud.postings import PostingCreate
from artemis.types.internal.crud.preferences import (
    EmploymentType,
    JobTitleSynonym,
    WorkEnvironment,
)
from artemis.types.internal.posting_parsing import JobPosting
from artemis.types.shared import BaseModel


async def add_metadata_to_posting(
    db: AsyncSession,
    posting: JobPosting,
    company_id: UUID,
    work_environment_options: list[WorkEnvironment],
    employment_type_options: list[EmploymentType],
    job_title_synonym_options: list[JobTitleSynonym],
) -> PostingCreate | None:
    usa = await read_country_by_name(db, name="United States")

    location = await infer_location(
        db,
        city__freetext=posting.city,
        country__freetext=posting.country,
    )

    if not usa or not location or location.country_id != usa.id:
        return None

    job_title_synonym_id = parse_job_title(
        title=posting.text, job_title_options=job_title_synonym_options
    )

    if not job_title_synonym_id:
        return None

    work_environment_id = await parse_work_environment(
        title=posting.text,
        posting_html_content=posting.content__html or "",
        work_environment=posting.work_environment,
        work_environment_options=work_environment_options,
        city=posting.city,
        link_href=posting.href,
    )

    if not work_environment_id:
        return None

    employment_type_id = await parse_employment_type(
        posting_html_content=posting.content__html or "",
        title=posting.text,
        employment_type=posting.employment_type,
        employment_type_options=employment_type_options,
    )

    if not employment_type_id:
        return None

    salary = await parse_salary(
        posting_html_content=posting.content__html or "",
        salary=posting.salary,
        link_href=posting.href,
    )

    years_of_experience = await parse_years_of_experience(
        posting_html_content=posting.content__html or "",
        link_href=posting.href,
        years_of_experience=posting.years_of_experience.years_of_experience,
    )

    return PostingCreate(
        company_id=company_id,
        link_text=posting.text,
        link_href=posting.href,
        content__html=posting.content__html,
        city__freetext=posting.city,
        country__freetext=posting.country,
        city_id=location.city_id,
        country_id=location.country_id,
        geo_subdivision_id=location.geo_subdivision_id,
        is_open=True,
        years_of_experience=years_of_experience,
        work_environment_id=work_environment_id,
        job_title_synonym_id=job_title_synonym_id,
        employment_type_id=employment_type_id,
        salary__minimum=salary.minimum if salary else None,
        salary__maximum=salary.maximum if salary else None,
    )


class PreparedPostings(BaseModel):
    postings: list[PostingCreate]
    llm_failure_count: int


async def prepare_postings_for_ingestion(
    db: AsyncSession,
    parsed_postings: list[JobPosting],
    company_id: UUID,
) -> PreparedPostings:
    work_environment_options = await list_work_environments(db)
    job_title_synonym_options = await list_job_title_synonyms(db)
    employment_type_options = await list_employment_types(db)

    postings: list[PostingCreate] = []
    llm_failure_count = 0

    for parsed_posting in parsed_postings:
        try:
            posting = await add_metadata_to_posting(
                db,
                company_id=company_id,
                posting=parsed_posting,
                work_environment_options=work_environment_options,
                employment_type_options=employment_type_options,
                job_title_synonym_options=job_title_synonym_options,
            )
        except AnthropicError:
            logger.exception(f"Claude failed to parse {parsed_posting.href}")
            llm_failure_count += 1
            continue

        if posting:
            postings.append(posting)

    return PreparedPostings(postings=postings, llm_failure_count=llm_failure_count)


class ATSExtractionResult(BaseModel):
    company_id: UUID
    postings: list[JobPosting]
    result_hash: str


async def extract_postings_from_ats(
    company: CompanyDoNotUseOnFrontEnd,
) -> ATSExtractionResult | None:
    if not company:
        return None

    parsed_postings = await company.ats.collect_postings()

    if not parsed_postings:
        return None

    extraction_result_hash = create_md5_hash(
        json.dumps([p.model_dump() for p in parsed_postings])
    )

    if extraction_result_hash == company.last_ats_extraction_response_content_hash:
        return None

    return ATSExtractionResult(
        company_id=company.id,
        postings=parsed_postings,
        result_hash=extraction_result_hash,
    )
