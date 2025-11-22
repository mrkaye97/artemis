from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine

import artemis.db.models  # noqa
from artemis.config import settings
from artemis.db.database import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def include_object(object, name, type_, reflected, compare_to):
    if "pgqueuer" in name:
        return False

    if "posting_true" in name:
        return False

    if "posting_false" in name:
        return False

    if (
        "application_posting_id_posting_is_open_posting_last_opened_fk" in name
        and name[-4:-1] == "fk_"
    ):
        return False
    if (
        "application_posting_id_posting_is_open_posting_last_opened_fk" in name
        and name[-5:-1] == "fkey"
    ):
        last_char = name[-1]
        try:
            int(last_char)
            return False
        except ValueError:
            pass

    if (
        type_ == "column"
        and not reflected
        and object.info.get("skip_autogenerate", False)
    ):
        return False
    else:
        return True


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_object=include_object,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(
        config.get_main_option("sqlalchemy.url") or settings.database_url
    )

    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_object=include_object,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
