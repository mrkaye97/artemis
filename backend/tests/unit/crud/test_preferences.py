import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.crud.preferences.cache import get_cached_user_preferences
from artemis.crud.preferences.job_title import create_job_field_preference
from artemis.crud.preferences.keywords import (
    create_keyword_preference,
    get_user_keyword_preferences,
)
from artemis.crud.users import create_user, update_user
from artemis.db.models import JobField, PreferenceFavoriteIgnoreEnum
from artemis.types.internal.crud.users import UserUpdate


@pytest.mark.asyncio()
async def test_user_update_callback(session: AsyncSession) -> None:
    user = await create_user(
        db=session,
        email="foo@bar.com",
        propelauth_user_id="foobar",
        email_frequency_days=7,
    )

    await update_user(
        db=session, id=user.id, updates=UserUpdate(preferences__minimum_salary=100_000)
    )

    cached_preferences = await get_cached_user_preferences(session, user.id)

    assert cached_preferences is not None
    assert cached_preferences.minimum_salary == 100_000


@pytest.mark.asyncio()
async def test_preference_update_callback(
    session: AsyncSession, engineering: JobField
) -> None:
    user = await create_user(
        db=session,
        email="foo@bar.com",
        propelauth_user_id="foobar",
        email_frequency_days=7,
    )

    await create_job_field_preference(
        db=session, user_id=user.id, job_field_id=engineering.id
    )

    cached_preferences = await get_cached_user_preferences(session, user.id)

    assert cached_preferences is not None
    assert len(cached_preferences.field_and_title) == 1
    assert cached_preferences.field_and_title[0].job_field_id == engineering.id
    assert cached_preferences.field_and_title[0].job_title_id is None


@pytest.mark.asyncio()
async def test_getting_keyword_preferences(session: AsyncSession) -> None:
    user = await create_user(
        db=session,
        email="foo@bar.com",
        propelauth_user_id="foobar",
        email_frequency_days=7,
    )

    db_prefs = await get_user_keyword_preferences(db=session, user_id=user.id)

    assert db_prefs == []


@pytest.mark.asyncio()
async def test_creating_and_updating(session: AsyncSession) -> None:
    user = await create_user(
        db=session,
        email="foo@bar.com",
        propelauth_user_id="foobar",
        email_frequency_days=7,
    )

    new_preferences = ["foo", "bar"]

    for p in new_preferences:
        await create_keyword_preference(
            db=session,
            user_id=user.id,
            keyword=p,
            status=PreferenceFavoriteIgnoreEnum.FAVORITED,
        )

    preferences = await get_user_keyword_preferences(session, user.id)

    assert [
        p.keyword
        for p in preferences
        if p.status == PreferenceFavoriteIgnoreEnum.FAVORITED
    ] == new_preferences
    assert [
        p.keyword
        for p in preferences
        if p.status == PreferenceFavoriteIgnoreEnum.EXCLUDED
    ] == []

    await create_keyword_preference(
        db=session,
        user_id=user.id,
        keyword="baz",
        status=PreferenceFavoriteIgnoreEnum.EXCLUDED,
    )

    preferences = await get_user_keyword_preferences(session, user.id)

    assert [
        p.keyword
        for p in preferences
        if p.status == PreferenceFavoriteIgnoreEnum.FAVORITED
    ] == new_preferences
    assert [
        p.keyword
        for p in preferences
        if p.status == PreferenceFavoriteIgnoreEnum.EXCLUDED
    ] == ["baz"]

    await create_keyword_preference(
        db=session,
        user_id=user.id,
        keyword="baz",
        status=PreferenceFavoriteIgnoreEnum.FAVORITED,
    )

    preferences = await get_user_keyword_preferences(session, user.id)

    assert [
        p.keyword
        for p in preferences
        if p.status == PreferenceFavoriteIgnoreEnum.FAVORITED
    ] == ["foo", "bar", "baz"]
    assert [
        p.keyword
        for p in preferences
        if p.status == PreferenceFavoriteIgnoreEnum.EXCLUDED
    ] == []

    result = await get_cached_user_preferences(session, user.id)

    assert result.boost_words == [
        p.keyword
        for p in preferences
        if p.status == PreferenceFavoriteIgnoreEnum.FAVORITED
    ]
    assert result.penalize_words == [
        p.keyword
        for p in preferences
        if p.status == PreferenceFavoriteIgnoreEnum.EXCLUDED
    ]
