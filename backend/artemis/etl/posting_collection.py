import json
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from artemis.common.core import create_md5_hash
from artemis.crud.cities import read_country_by_name
from artemis.crud.preferences.employment_type import list_employment_types
from artemis.crud.preferences.job_title import list_job_title_synonyms
from artemis.crud.preferences.work_environment import list_work_environments
from artemis.services.ats import infer_ats_from_name
from artemis.services.location import infer_location
from artemis.services.posting_parsing.core import parse_job_title
from artemis.services.posting_parsing.employment_type import parse_employment_type
from artemis.services.posting_parsing.salary import parse_salary
from artemis.services.posting_parsing.v2.parse import (
    PostingMetadata,
    SalaryRange,
    parse_posting,
)
from artemis.services.posting_parsing.work_environment import parse_work_environment
from artemis.services.posting_parsing.years_of_experience import (
    parse_years_of_experience,
)
from artemis.types.internal.crud.companies import CompanyDoNotUseOnFrontEnd
from artemis.types.internal.crud.postings import PostingCreate
from artemis.types.internal.crud.preferences import (
    EmploymentType,
    JobTitleSynonym,
    WorkEnvironment,
)
from artemis.types.internal.posting_parsing import (
    EmploymentType as EmploymentTypeParser,
)
from artemis.types.internal.posting_parsing import JobPosting
from artemis.types.internal.posting_parsing import Salary as SalaryParser
from artemis.types.internal.posting_parsing import (
    WorkEnvironment as WorkEnvironmentParser,
)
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

    should_use_llm = (
        location.country_id == (usa.id if usa else 0)
        and job_title_synonym_id is not None
    )

    default_metadata = PostingMetadata(
        years_of_experience=None,
        salary_range=SalaryRange(minimum=None, maximum=None),
        location=None,
        work_environment=None,
        employment_type=None,
    )

    metadata = (
        (await parse_posting(posting) or default_metadata)
        if should_use_llm
        else default_metadata
    )

    if should_use_llm and not location.city_id:
        location = await infer_location(
            db,
            city__freetext=metadata.location,
            country__freetext=posting.country,
        )

    if not location.country_id or location.country_id != usa.id:
        return None

    work_environment_id = await parse_work_environment(
        title=posting.text,
        posting_html_content=posting.content__html or "",
        work_environment=WorkEnvironmentParser(
            work_environment=metadata.work_environment
        )
        if should_use_llm and metadata.work_environment
        else posting.work_environment,
        work_environment_options=work_environment_options,
        city=posting.city,
        link_href=posting.href,
    )

    if not work_environment_id:
        return None

    employment_type_id = await parse_employment_type(
        posting_html_content=posting.content__html or "",
        title=posting.text,
        employment_type=EmploymentTypeParser(employment_type=metadata.employment_type)
        if should_use_llm and metadata.employment_type
        else posting.employment_type,
        employment_type_options=employment_type_options,
    )

    if not employment_type_id:
        return None

    salary = await parse_salary(
        posting_html_content=posting.content__html or "",
        salary=SalaryParser(
            minimum=metadata.salary_range.minimum,
            maximum=metadata.salary_range.maximum,
        )
        if should_use_llm
        and metadata.salary_range.minimum
        and metadata.salary_range.maximum
        else posting.salary,
        link_href=posting.href,
    )

    years_of_experience = await parse_years_of_experience(
        posting_html_content=posting.content__html or "",
        link_href=posting.href,
        years_of_experience=metadata.years_of_experience
        if should_use_llm and metadata.years_of_experience
        else posting.years_of_experience.years_of_experience,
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


async def prepare_postings_for_ingestion(
    db: AsyncSession,
    parsed_postings: list[JobPosting],
    company_id: UUID,
) -> list[PostingCreate]:
    work_environment_options = await list_work_environments(db)
    job_title_synonym_options = await list_job_title_synonyms(db)
    employment_type_options = await list_employment_types(db)

    ## N + 1 query could be here, maybe expunge will fix it
    # db.expunge_all()
    return [
        x
        for parsed_posting in parsed_postings
        if (
            x := await add_metadata_to_posting(
                db,
                company_id=company_id,
                posting=parsed_posting,
                work_environment_options=work_environment_options,
                employment_type_options=employment_type_options,
                job_title_synonym_options=job_title_synonym_options,
            )
        )
    ]


class ATSExtractionResult(BaseModel):
    company_id: UUID
    postings: list[JobPosting]
    result_hash: str


async def extract_postings_from_ats(
    company: CompanyDoNotUseOnFrontEnd,
) -> ATSExtractionResult | None:
    if not company:
        return None

    ats = infer_ats_from_name(ats_name=company.ats.value)

    if not ats:
        raise ValueError(f"Could not infer ATS from {company.ats} for {company.name}")

    parsed_postings = await ats(api_url=company.ats_api_url).collect_postings()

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
