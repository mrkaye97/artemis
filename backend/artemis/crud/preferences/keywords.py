from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from artemis.db.models import KeywordPreference as KeywordPreferenceModel
from artemis.db.models import PreferenceFavoriteIgnore
from artemis.types.internal.crud.preferences import KeywordPreference


async def get_user_keyword_preferences(
    db: AsyncSession, user_id: UUID | None
) -> list[KeywordPreference]:
    keywords = (
        await db.scalars(
            select(KeywordPreferenceModel).filter(
                KeywordPreferenceModel.user_id == user_id
            )
        )
    ).all()

    return [
        KeywordPreference(
            user_id=k.user_id,
            keyword=k.keyword,
            status=k.status,
        )
        for k in keywords
    ]


async def create_keyword_preference(
    db: AsyncSession, status: PreferenceFavoriteIgnore, user_id: UUID, keyword: str
) -> None:
    await db.execute(
        insert(KeywordPreferenceModel)
        .values(
            user_id=user_id,
            keyword=keyword,
            status=status,
        )
        .on_conflict_do_update(
            index_elements=["user_id", "keyword"], set_=dict(status=status)
        )
    )
    await db.commit()


async def delete_keyword_preference(
    db: AsyncSession, user_id: UUID, keyword: str
) -> None:
    await db.execute(
        delete(KeywordPreferenceModel).filter(
            KeywordPreferenceModel.user_id == user_id,
            KeywordPreferenceModel.keyword == keyword,
        )
    )

    await db.commit()
