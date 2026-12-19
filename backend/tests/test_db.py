from pathlib import Path

from app.config import BACKEND_DIR, Settings
from app.db import engine


def test_sqlite_enforces_foreign_keys():
    if engine.dialect.name != "sqlite":
        return  # Postgres always enforces them
    with engine.connect() as conn:
        assert conn.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1


def test_paths_do_not_depend_on_working_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("DATABASE_URL", raising=False)

    settings = Settings(_env_file=None)

    assert Settings.model_config["env_file"] == BACKEND_DIR / ".env"
    db_file = Path(settings.database_url.removeprefix("sqlite:///"))
    assert db_file.parent == BACKEND_DIR
