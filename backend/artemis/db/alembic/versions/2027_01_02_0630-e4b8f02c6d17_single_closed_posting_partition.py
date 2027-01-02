"""store closed postings in a single partition and drop the unused search index

Revision ID: e4b8f02c6d17
Revises: 7c1e5a9d3b42
Create Date: 2027-01-02 06:30:00.000000+00:00

"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e4b8f02c6d17"
down_revision: Union[str, None] = "7c1e5a9d3b42"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

APPLICATION_POSTING_FK = (
    "application_posting_id_posting_is_open_posting_last_opened_fkey"
)

COPY_CLOSED_POSTINGS = """
    DO $$
    DECLARE
        insertable_columns TEXT;
    BEGIN
        SELECT string_agg(quote_ident(attname), ', ' ORDER BY attnum)
        INTO insertable_columns
        FROM pg_attribute
        WHERE
            attrelid = 'posting'::regclass
            AND attnum > 0
            AND NOT attisdropped
            AND attgenerated = '';

        EXECUTE format(
            'INSERT INTO posting (%1$s) SELECT %1$s FROM old_posting_false',
            insertable_columns
        );
    END
    $$
"""


def detach_closed_postings() -> None:
    ## Postgres refuses to detach a partition while applications reference its rows
    op.drop_constraint(APPLICATION_POSTING_FK, "application", type_="foreignkey")
    op.execute("ALTER TABLE posting DETACH PARTITION posting_false")
    op.execute("ALTER TABLE posting_false RENAME TO old_posting_false")


def copy_closed_postings_back() -> None:
    op.execute(COPY_CLOSED_POSTINGS)
    op.execute("DROP TABLE old_posting_false")
    op.create_foreign_key(
        APPLICATION_POSTING_FK,
        "application",
        "posting",
        ["posting_id", "posting_is_open", "posting_last_opened_at"],
        ["id", "is_open", "last_opened_at"],
        ondelete="CASCADE",
        onupdate="CASCADE",
    )
    op.execute("ANALYZE posting")


def upgrade() -> None:
    op.drop_index("ix_posting_content_search", table_name="posting")
    detach_closed_postings()
    op.execute("CREATE TABLE posting_false PARTITION OF posting FOR VALUES IN (FALSE)")
    copy_closed_postings_back()


def downgrade() -> None:
    detach_closed_postings()
    op.execute(
        """
        CREATE TABLE posting_false
            PARTITION OF posting
            FOR VALUES IN (FALSE)
            PARTITION BY RANGE (last_opened_at)
        """
    )
    op.execute(
        """
        DO $$
        DECLARE
            week DATE;
        BEGIN
            FOR week IN
                SELECT date_trunc('week', last_opened_at)::DATE FROM old_posting_false
                UNION
                SELECT date_trunc('week', now())::DATE
                UNION
                SELECT date_trunc('week', now())::DATE + 7
            LOOP
                EXECUTE format(
                    'CREATE TABLE %I PARTITION OF posting_false FOR VALUES FROM (%L) TO (%L)',
                    'posting_false_' || to_char(week, 'YYYY_MM_DD'),
                    week,
                    week + 7
                );
            END LOOP;
        END
        $$
        """
    )
    copy_closed_postings_back()
    op.create_index(
        "ix_posting_content_search",
        "posting",
        ["content_search_vector"],
        postgresql_using="gin",
    )
