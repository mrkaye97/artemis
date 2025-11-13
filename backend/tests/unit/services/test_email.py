import re
from unittest.mock import Mock
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.crud.companies import create_company
from artemis.crud.digest_email import get_users_for_digest_email_send
from artemis.crud.postings import create_posting
from artemis.crud.preferences.job_title import create_job_title_preference
from artemis.crud.users import create_user, update_user
from artemis.db.models import JobTitle
from artemis.services.email import (
    SES_CLIENT,
    render_digest_email_template,
    render_link_template,
    send_email,
)
from artemis.services.posting_search import PostingSearchService
from artemis.types.internal.crud.companies import CompanyCreate
from artemis.types.internal.crud.postings import EmailablePosting, PostingCreate
from artemis.types.internal.crud.users import UserUpdate


@pytest.mark.asyncio()
async def test_posting_ad_creation() -> None:
    ad = render_link_template(
        posting=EmailablePosting(
            company_name="foo",
            favicon_url="bar",
            zen_posting_url="baz",
            posting_title="qux",
        )
    )

    """Test that the company name is present"""
    assert "foo" in ad

    """Test that the favicon is present"""
    assert "bar" in ad

    """Test that the posting link is present"""
    assert "baz" in ad

    """Test that the posting title is present"""
    assert "qux" in ad


@pytest.mark.asyncio()
async def test_email_html_link_ordering() -> None:
    html = render_digest_email_template(
        postings=[
            EmailablePosting(
                company_name="fake_company_1",
                favicon_url="bar",
                zen_posting_url="foo.com",
                posting_title="aaa",
            ),
            EmailablePosting(
                company_name="fake_company_2",
                favicon_url="bar",
                zen_posting_url="foo.com",
                posting_title="bbb",
            ),
            EmailablePosting(
                company_name="fake_company_3",
                favicon_url="bar",
                zen_posting_url="foo.com",
                posting_title="ccc",
            ),
        ],
        first_name="matt",
    )

    company_indices = [
        int(re.findall(r"fake_company_(\d)", string=line)[0])
        for line in html.split("\n")
        if "fake_company" in line
    ]

    """Companies should be alphabetically ordered"""
    assert company_indices == [1, 2, 3]


@pytest.mark.asyncio()
async def test_users_to_email(
    session: AsyncSession,
    posting_search_service: PostingSearchService,
    software_engineer: JobTitle,
) -> None:
    company = await create_company(
        db=session,
        company=CompanyCreate(
            name="test",
            ats_api_url="https://boards-api.greenhouse.io/v1/boards/foo/jobs",
            site_url="https://test.com",
            ats_name="Greenhouse",
            description="Foo bar baz",
            board_url="https://boards.greenhouse.io/foo",
            staging_area_id=9,
        ),
    )

    user_1 = await create_user(
        db=session,
        email="kaye.dev",
        email_frequency_days=1,
        first_name="matt",
        propelauth_user_id=str(uuid4()),
    )

    await create_job_title_preference(
        db=session, user_id=user_1.id, job_title_id=software_engineer.job_title_id
    )

    user_2 = await create_user(
        db=session,
        email="mk.dev",
        email_frequency_days=1000,
        first_name="matt",
        propelauth_user_id=str(uuid4()),
    )

    await create_job_title_preference(
        db=session, user_id=user_2.id, job_title_id=software_engineer.job_title_id
    )

    user_3 = await create_user(
        db=session,
        email="foo.dev",
        email_frequency_days=1000,
        first_name="matt",
        propelauth_user_id=str(uuid4()),
    )

    await create_posting(
        db=session,
        es=posting_search_service,
        posting=PostingCreate(
            company_id=company.id,
            link_text="foo",
            link_href="bar",
            content__html="Foo bar baz",
        ),
    )

    user_ids = await get_users_for_digest_email_send(db=session)

    assert user_1.id in user_ids
    assert user_2.id not in user_ids

    """A user with no job title preferences should not receive emails"""
    assert user_3.id not in user_ids


@pytest.mark.asyncio()
async def test_send_email_success(mocker) -> None:
    mocker.patch.object(SES_CLIENT, "send_email")

    mock_recipient = Mock()
    mock_recipient.email = "test@example.com"
    mock_recipient.email_is_unsubscribed = False

    mock_html_content = "<p>Mock email content</p>"

    result = await send_email(
        recipient=mock_recipient, html_content=mock_html_content, subject="Test Subject"
    )

    assert result is True
    SES_CLIENT.send_email.assert_called_once()


@pytest.mark.asyncio()
async def test_send_email_unsubscribed(session: AsyncSession, mocker) -> None:
    user = await create_user(
        db=session,
        email="foo.dev",
        email_frequency_days=1000,
        first_name="matt",
        propelauth_user_id=str(uuid4()),
    )

    user = await update_user(
        db=session, id=user.id, updates=UserUpdate(email_is_unsubscribed=True)
    )

    mocker.patch.object(SES_CLIENT, "send_email")
    mock_html_content = "<p>Mock email content</p>"

    result = await send_email(
        recipient=user, html_content=mock_html_content, subject="Test Subject"
    )

    assert result is False
    SES_CLIENT.send_email.assert_not_called()
