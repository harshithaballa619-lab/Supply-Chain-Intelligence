from app.database.connection import DATABASE_PATH, _resolve_database_url


def test_postgresql_url_uses_psycopg_driver_and_preserves_query_parameters():
    url = _resolve_database_url(
        "postgresql://user:password@ep-example.neon.tech/linkwise"
        "?sslmode=require&channel_binding=require"
    )

    assert url == (
        "postgresql+psycopg://user:password@ep-example.neon.tech/linkwise"
        "?sslmode=require&channel_binding=require"
    )


def test_legacy_postgres_url_uses_psycopg_driver():
    url = _resolve_database_url("postgres://user:password@db.example/linkwise")

    assert url == "postgresql+psycopg://user:password@db.example/linkwise"


def test_missing_database_url_keeps_local_sqlite_default():
    assert _resolve_database_url(None) == f"sqlite:///{DATABASE_PATH.as_posix()}"
