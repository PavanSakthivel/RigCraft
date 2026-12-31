"""App settings, read from environment variables or backend/.env.

Copy .env.example to .env to override the defaults on your machine.
"""

from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/ — anchors file paths so commands work from any directory.
BACKEND_DIR = Path(__file__).resolve().parent.parent


def normalize_database_url(url: str) -> str:
    """Point Postgres URLs at the psycopg 3 driver.

    Supabase and most hosts hand out postgresql:// (or postgres://) URLs, which
    SQLAlchemy would otherwise read as a request for the older psycopg2 driver.
    """
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url.removeprefix(prefix)
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", env_file_encoding="utf-8")

    # SQLite file in backend/ locally; set to a Postgres URL (Neon/Supabase) in production.
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'rigcraft.db').as_posix()}"

    @field_validator("database_url")
    @classmethod
    def _use_psycopg(cls, url: str) -> str:
        return normalize_database_url(url)

    # Frontend origins allowed to call the API (Vite dev server by default).
    cors_origins: list[str] = ["http://localhost:5173"]


settings = Settings()
