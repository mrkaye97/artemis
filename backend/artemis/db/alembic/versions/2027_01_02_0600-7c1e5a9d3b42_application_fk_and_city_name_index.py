"""update applications when their posting opens or closes, and index city names

Revision ID: 7c1e5a9d3b42
Revises: 32d552c23e61
Create Date: 2027-01-02 06:00:00.000000+00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "7c1e5a9d3b42"
down_revision: Union[str, None] = "32d552c23e61"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

APPLICATION_POSTING_FK = (
    "application_posting_id_posting_is_open_posting_last_opened_fkey"
)


def replace_application_posting_fk(onupdate: str | None) -> None:
    op.drop_constraint(APPLICATION_POSTING_FK, "application", type_="foreignkey")
    op.create_foreign_key(
        APPLICATION_POSTING_FK,
        "application",
        "posting",
        ["posting_id", "posting_is_open", "posting_last_opened_at"],
        ["id", "is_open", "last_opened_at"],
        ondelete="CASCADE",
        onupdate=onupdate,
    )


def upgrade() -> None:
    replace_application_posting_fk(onupdate="CASCADE")
    op.create_index("ix_city_lower_name", "city", [sa.text("lower(name)")])


def downgrade() -> None:
    op.drop_index("ix_city_lower_name", table_name="city")
    replace_application_posting_fk(onupdate=None)
