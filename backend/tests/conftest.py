import os

import pytest
from alembic import command
from alembic.config import Config

from app.config import BACKEND_DIR, normalize_database_url
from app.db import make_engine

# Set to a throwaway Postgres database to run every test on Postgres instead of SQLite.
# CI does this; the database is wiped before and after each test.
POSTGRES_URL = os.environ.get("TEST_DATABASE_URL")


@pytest.fixture
def engine(tmp_path):
    """A fresh database built by running the real Alembic migrations: SQLite unless
    TEST_DATABASE_URL names a Postgres database."""
    url = (
        normalize_database_url(POSTGRES_URL)
        if POSTGRES_URL
        else f"sqlite:///{(tmp_path / 'test.db').as_posix()}"
    )
    config = Config(BACKEND_DIR / "alembic.ini")
    config.set_main_option("sqlalchemy.url", url)
    if POSTGRES_URL:
        command.downgrade(config, "base")
    command.upgrade(config, "head")

    test_engine = make_engine(url)
    yield test_engine
    test_engine.dispose()
    if POSTGRES_URL:
        command.downgrade(config, "base")
