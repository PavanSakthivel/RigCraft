"""Database engine, session factory and the base class for all models."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine, MetaData, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


def make_engine(url: str) -> Engine:
    """Create an engine; tests call this to get a throwaway SQLite database."""
    is_sqlite = url.startswith("sqlite")
    # SQLite only allows the thread that opened a connection to use it by default;
    # FastAPI serves requests from a thread pool, so that check is turned off.
    connect_args = {"check_same_thread": False} if is_sqlite else {}
    # A free host sleeps, and the database's pooler closes idle connections, so check
    # each pooled connection before use; keep the pool small for the pooler's limits.
    pool = {} if is_sqlite else {"pool_pre_ping": True, "pool_size": 3, "max_overflow": 2}
    new_engine = create_engine(url, connect_args=connect_args, **pool)

    if is_sqlite:
        # SQLite ignores foreign keys unless asked, while Postgres always enforces them.
        # Turning them on locally catches broken references before deployment.
        @event.listens_for(new_engine, "connect")
        def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return new_engine


engine = make_engine(settings.database_url)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


# Fixed names for indexes and constraints, so Alembic can find them again later
# (SQLite migrations rebuild tables and need to know what each constraint is called).
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Every SQLAlchemy model in app/models inherits from this."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def get_db() -> Iterator[Session]:
    """FastAPI dependency: one session per request, always closed afterwards."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Use as a route parameter type: `def route(db: DbSession)`.
DbSession = Annotated[Session, Depends(get_db)]
