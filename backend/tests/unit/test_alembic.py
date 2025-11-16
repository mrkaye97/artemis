from tests.conftest import PostgresContainer


def test_migration_not_needed():
    with PostgresContainer.create(database="artemis") as postgres:
        postgres.migrate()
        postgres.check()


def test_up_down():
    with PostgresContainer.create(database="artemis") as postgres:
        postgres.migrate("head")
        postgres.migrate("base")
