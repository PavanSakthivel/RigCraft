from app.config import normalize_database_url


def test_postgres_urls_use_the_psycopg_driver():
    supabase = "postgresql://postgres.abc:pw@aws-0-ap-south-1.pooler.supabase.com:5432/postgres"
    assert normalize_database_url(supabase).startswith("postgresql+psycopg://postgres.abc:pw@")
    assert normalize_database_url("postgres://u:p@h/db") == "postgresql+psycopg://u:p@h/db"


def test_other_urls_are_left_alone():
    assert normalize_database_url("sqlite:///rigcraft.db") == "sqlite:///rigcraft.db"
    assert (
        normalize_database_url("postgresql+psycopg://u:p@h/db") == "postgresql+psycopg://u:p@h/db"
    )
