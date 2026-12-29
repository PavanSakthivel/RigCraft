import pytest
from alembic import command
from alembic.config import Config

from app.config import BACKEND_DIR
from app.db import make_engine


@pytest.fixture
def engine(tmp_path):
    """A fresh SQLite file, built by running the real Alembic migrations."""
    url = f"sqlite:///{(tmp_path / 'test.db').as_posix()}"
    config = Config(BACKEND_DIR / "alembic.ini")
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "head")

    test_engine = make_engine(url)
    yield test_engine
    test_engine.dispose()
