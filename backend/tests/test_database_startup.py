import asyncio

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import main
from app.database.connection import DATABASE_PATH
from app.models import Company


def test_startup_creates_all_tables_and_preserves_existing_data(monkeypatch):
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    monkeypatch.setattr(main, "engine", test_engine)
    test_session = sessionmaker(bind=test_engine)

    Company.__table__.create(bind=test_engine)
    with test_session.begin() as db:
        db.add(Company(name="Existing company"))

    async def run_startup():
        async with main.app.router.lifespan_context(main.app):
            assert set(inspect(test_engine).get_table_names()) == {
                "companies",
                "facilities",
                "trade_flows",
            }

    try:
        asyncio.run(run_startup())
        asyncio.run(run_startup())

        with test_session() as db:
            assert db.query(Company).filter_by(
                name="Existing company"
            ).one()
    finally:
        test_engine.dispose()


def test_database_path_is_anchored_to_backend_data_directory():
    assert DATABASE_PATH.is_absolute()
    assert DATABASE_PATH.parent.name == "data"
    assert DATABASE_PATH.parent.parent.name == "backend"
