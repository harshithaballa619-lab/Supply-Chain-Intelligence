from datetime import datetime

import pytest
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.exc import SQLAlchemyError

from app.models import Company, Facility, TradeFlow
from scripts.migrate_sqlite_to_postgres import (
    MigrationConflict,
    create_read_only_source_engine,
    migrate_data,
    _sequence_restart_value,
)


MODELS = (Company, Facility, TradeFlow)


@pytest.fixture
def source_and_target():
    source_engine = create_engine("sqlite:///:memory:")
    target_engine = create_engine("sqlite:///:memory:")
    for engine in (source_engine, target_engine):
        for model in MODELS:
            model.__table__.create(bind=engine)
    yield source_engine, target_engine
    source_engine.dispose()
    target_engine.dispose()


def _insert(engine, model, **values):
    with engine.begin() as connection:
        connection.execute(model.__table__.insert().values(**values))


def _count(engine, model):
    with engine.connect() as connection:
        return connection.execute(
            select(func.count(model.__table__.c.id))
        ).scalar_one()


def test_source_engine_is_read_only(tmp_path):
    path = tmp_path / "source.sqlite"
    writable_engine = create_engine(f"sqlite:///{path.as_posix()}")
    Company.__table__.create(bind=writable_engine)
    writable_engine.dispose()

    source_engine = create_read_only_source_engine(path)
    try:
        with source_engine.connect() as connection:
            assert connection.execute(
                text("SELECT COUNT(*) FROM companies")
            ).scalar_one() == 0
            with pytest.raises(SQLAlchemyError):
                connection.execute(text("DELETE FROM companies"))
    finally:
        source_engine.dispose()


def test_conflicting_primary_key_aborts_before_writing(source_and_target):
    source_engine, target_engine = source_and_target
    _insert(
        source_engine,
        Company,
        id=1,
        name="Company",
        data_source="GLEIF",
    )
    _insert(
        source_engine,
        Facility,
        id=1,
        os_id="source-os-id",
    )
    _insert(
        target_engine,
        Facility,
        id=1,
        os_id="different-os-id",
    )

    with pytest.raises(MigrationConflict) as error:
        migrate_data(source_engine, target_engine, dry_run=False)

    assert "primary key id=1" in error.value.conflicts[0]
    assert _count(target_engine, Company) == 0
    assert _count(target_engine, Facility) == 1


def test_unique_key_conflict_with_different_id_aborts(source_and_target):
    source_engine, target_engine = source_and_target
    _insert(
        source_engine,
        Facility,
        id=2,
        os_id="shared-os-id",
    )
    _insert(
        target_engine,
        Facility,
        id=1,
        os_id="shared-os-id",
    )

    with pytest.raises(MigrationConflict) as error:
        migrate_data(source_engine, target_engine, dry_run=False)

    assert any("key (os_id)" in conflict for conflict in error.value.conflicts)
    assert _count(target_engine, Facility) == 1


def test_company_records_with_same_name_and_different_leis_are_accepted(
    source_and_target,
):
    source_engine, target_engine = source_and_target
    _insert(
        source_engine,
        Company,
        id=1,
        name="Shared company name",
        lei="LEI-ONE",
        data_source="GLEIF",
    )
    _insert(
        source_engine,
        Company,
        id=2,
        name="Shared company name",
        lei="LEI-TWO",
        data_source="GLEIF",
    )

    plans = migrate_data(source_engine, target_engine, dry_run=False)

    company_plan = next(plan for plan in plans if plan.table_name == "companies")
    assert len(company_plan.rows_to_insert) == 2
    assert _count(target_engine, Company) == 2


def test_trade_flows_are_not_rejected_for_undeclared_logical_key(
    source_and_target,
):
    source_engine, target_engine = source_and_target
    shared_key = {
        "reporter_code": 1,
        "reporter_country": "Reporter",
        "partner_code": 2,
        "partner_country": "Partner",
        "year": 2024,
        "flow": "Import",
        "product_code": "PRODUCT",
    }
    _insert(
        source_engine,
        TradeFlow,
        id=1,
        trade_value_usd=100.0,
        **shared_key,
    )
    _insert(
        source_engine,
        TradeFlow,
        id=2,
        trade_value_usd=200.0,
        **shared_key,
    )

    plans = migrate_data(source_engine, target_engine, dry_run=False)

    trade_plan = next(plan for plan in plans if plan.table_name == "trade_flows")
    assert len(trade_plan.rows_to_insert) == 2
    assert _count(target_engine, TradeFlow) == 2


def test_identical_existing_rows_are_skipped_on_repeat(source_and_target):
    source_engine, target_engine = source_and_target
    _insert(
        source_engine,
        Facility,
        id=23,
        os_id="same-os-id",
        name="Existing facility",
    )

    first_run = migrate_data(source_engine, target_engine, dry_run=False)
    second_run = migrate_data(source_engine, target_engine, dry_run=False)

    first_plan = next(plan for plan in first_run if plan.table_name == "facilities")
    second_plan = next(
        plan for plan in second_run if plan.table_name == "facilities"
    )
    assert len(first_plan.rows_to_insert) == 1
    assert len(second_plan.rows_to_insert) == 0
    assert second_plan.matching_rows == 1
    assert _count(target_engine, Facility) == 1


def test_dry_run_reports_inserts_without_writing(source_and_target):
    source_engine, target_engine = source_and_target
    _insert(source_engine, Company, id=1, name="Company", data_source="GLEIF")

    plans = migrate_data(source_engine, target_engine, dry_run=True)

    company_plan = next(plan for plan in plans if plan.table_name == "companies")
    assert len(company_plan.rows_to_insert) == 1
    assert _count(target_engine, Company) == 0


def test_timestamp_and_nullable_values_are_preserved(source_and_target):
    source_engine, target_engine = source_and_target
    created_at = datetime(2024, 5, 6, 7, 8, 9)
    _insert(
        source_engine,
        Company,
        id=1,
        name="Company",
        data_source="GLEIF",
        website=None,
        created_at=created_at,
    )

    migrate_data(source_engine, target_engine, dry_run=False)

    with target_engine.connect() as connection:
        row = connection.execute(
            select(Company.__table__.c.created_at, Company.__table__.c.website)
        ).one()
    assert row.created_at == created_at
    assert row.website is None


@pytest.mark.parametrize(
    ("max_id", "last_value", "is_called", "increment", "expected"),
    [
        (2879, 5, True, 1, 2880),
        (5, 100, True, 1, 101),
        (5, 1, False, 1, 6),
    ],
)
def test_sequence_restart_keeps_next_id_above_data_and_existing_sequence(
    max_id,
    last_value,
    is_called,
    increment,
    expected,
):
    assert (
        _sequence_restart_value(max_id, last_value, is_called, increment)
        == expected
    )


def test_insert_failure_rolls_back_all_tables(source_and_target):
    source_engine, target_engine = source_and_target
    _insert(source_engine, Company, id=1, name="Company", data_source="GLEIF")
    _insert(source_engine, Facility, id=1, os_id="first")
    _insert(source_engine, Facility, id=2, os_id="second")

    with target_engine.begin() as connection:
        connection.exec_driver_sql(
            """
            CREATE TRIGGER reject_second_facility
            BEFORE INSERT ON facilities
            WHEN NEW.id = 2
            BEGIN
                SELECT RAISE(ABORT, 'simulated insert failure');
            END
            """
        )

    with pytest.raises(SQLAlchemyError):
        migrate_data(source_engine, target_engine, dry_run=False)

    assert _count(target_engine, Company) == 0
    assert _count(target_engine, Facility) == 0
    assert _count(target_engine, TradeFlow) == 0
