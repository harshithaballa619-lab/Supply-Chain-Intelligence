from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from math import isnan
from pathlib import Path
from typing import Any
from urllib.parse import quote

from sqlalchemy import URL, create_engine, func, inspect, select, text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.sql.schema import UniqueConstraint
from sqlalchemy.sql.sqltypes import DateTime

BACKEND_DIR = Path(__file__).resolve().parents[1]
SOURCE_DATABASE_PATH = BACKEND_DIR / "data" / "linkwise.db"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

_MODELS: tuple[type, ...] | None = None


class MigrationError(Exception):
    pass


class MigrationConflict(MigrationError):
    def __init__(self, conflicts: list[str]):
        self.conflicts = conflicts
        super().__init__("Conflicting source and target records were found.")


@dataclass
class TablePlan:
    model: type
    source_rows: list[dict[str, Any]]
    rows_to_insert: list[dict[str, Any]]
    matching_rows: int
    target_rows_before: int
    final_min_id: int | None
    final_max_id: int | None

    @property
    def table_name(self) -> str:
        return self.model.__table__.name

    @property
    def final_rows(self) -> int:
        return self.target_rows_before + len(self.rows_to_insert)


def _get_models() -> tuple[type, ...]:
    global _MODELS
    if _MODELS is None:
        from app.models import Company, Facility, TradeFlow

        _MODELS = (Company, Facility, TradeFlow)
    return _MODELS


def create_read_only_source_engine(path: Path = SOURCE_DATABASE_PATH) -> Engine:
    if not path.is_file():
        raise MigrationError("The source SQLite database file does not exist.")

    encoded_path = quote(path.resolve().as_posix(), safe="/:")
    source_uri = f"file:{encoded_path}?mode=ro"
    url = URL.create(
        "sqlite+pysqlite",
        database=source_uri,
        query={"uri": "true"},
    )
    return create_engine(url)


def _normalize_row(model: type, row: dict[str, Any]) -> dict[str, Any]:
    normalized = {}
    for column in model.__table__.columns:
        value = row[column.name]
        if value is not None and isinstance(column.type, DateTime):
            if isinstance(value, str):
                value = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if not isinstance(value, datetime):
                raise MigrationError(
                    f"{model.__table__.name}.{column.name} contains an "
                    "unsupported timestamp value."
                )
            if value.tzinfo is None:
                # SQLite CURRENT_TIMESTAMP is UTC but is returned without tzinfo.
                value = value.replace(tzinfo=timezone.utc)
            else:
                value = value.astimezone(timezone.utc)
        normalized[column.name] = value
    return normalized


def _read_source_rows(source_engine: Engine) -> dict[type, list[dict[str, Any]]]:
    if source_engine.dialect.name != "sqlite":
        raise MigrationError("The source database must be SQLite.")

    models = _get_models()
    rows_by_model = {}
    with source_engine.connect() as connection:
        connection.exec_driver_sql("BEGIN")
        inspector = inspect(connection)
        source_tables = set(inspector.get_table_names())
        for model in models:
            table = model.__table__
            if table.name not in source_tables:
                raise MigrationError(
                    f"Source table {table.name} is missing."
                )

            source_columns = {
                column["name"]
                for column in inspector.get_columns(table.name)
            }
            missing_columns = {
                column.name for column in table.columns
            } - source_columns
            if missing_columns:
                names = ", ".join(sorted(missing_columns))
                raise MigrationError(
                    f"Source table {table.name} is missing modeled columns: "
                    f"{names}."
                )

            result = connection.execute(
                select(table).order_by(table.c.id)
            )
            rows_by_model[model] = [
                _normalize_row(model, dict(row))
                for row in result.mappings()
            ]
    return rows_by_model


def _validate_target_schema(connection: Connection) -> None:
    inspector = inspect(connection)
    target_tables = set(inspector.get_table_names())
    for model in _get_models():
        table = model.__table__
        if table.name not in target_tables:
            raise MigrationError(
                f"Target table {table.name} is missing; create and verify "
                "the schema before migrating."
            )

        target_columns = {
            column["name"]
            for column in inspector.get_columns(table.name)
        }
        modeled_columns = {column.name for column in table.columns}
        missing_columns = modeled_columns - target_columns
        extra_columns = target_columns - modeled_columns
        if missing_columns or extra_columns:
            details = []
            if missing_columns:
                details.append("missing: " + ", ".join(sorted(missing_columns)))
            if extra_columns:
                details.append("unexpected: " + ", ".join(sorted(extra_columns)))
            raise MigrationError(
                f"Target table {table.name} does not match the models "
                f"({'; '.join(details)})."
            )


def _unique_key_definitions(
    model: type,
) -> list[tuple[tuple[str, ...], bool]]:
    table = model.__table__
    definitions: dict[tuple[str, ...], bool] = {}

    for column in table.columns:
        if column.unique:
            definitions[(column.name,)] = True

    for constraint in table.constraints:
        if isinstance(constraint, UniqueConstraint):
            columns = tuple(column.name for column in constraint.columns)
            definitions[columns] = True

    for index in table.indexes:
        if index.unique:
            columns = tuple(column.name for column in index.columns)
            definitions[columns] = True

    return sorted(definitions.items())


def _key_token(
    row: dict[str, Any],
    columns: tuple[str, ...],
    nulls_are_distinct: bool,
) -> tuple[Any, ...] | None:
    values = tuple(row[column] for column in columns)
    if nulls_are_distinct and any(value is None for value in values):
        return None
    return values


def _values_equal(left: Any, right: Any) -> bool:
    if isinstance(left, float) and isinstance(right, float):
        if isnan(left) and isnan(right):
            return True
    return left == right


def _rows_equal(model: type, left: dict[str, Any], right: dict[str, Any]) -> bool:
    left = _normalize_row(model, left)
    right = _normalize_row(model, right)
    return all(
        _values_equal(left[column.name], right[column.name])
        for column in model.__table__.columns
    )


def _plan_table(
    connection: Connection,
    model: type,
    source_rows: list[dict[str, Any]],
) -> tuple[TablePlan, list[str]]:
    table = model.__table__
    target_rows = [
        _normalize_row(model, dict(row))
        for row in connection.execute(select(table)).mappings()
    ]
    target_by_id = {row["id"]: row for row in target_rows}
    source_by_id: dict[int, dict[str, Any]] = {}
    conflicts: set[str] = set()

    for row in source_rows:
        row_id = row["id"]
        if row_id is None:
            conflicts.add(f"{table.name}: source row has a null primary key.")
        elif row_id in source_by_id:
            conflicts.add(
                f"{table.name}: source contains duplicate primary key "
                f"id={row_id}."
            )
        else:
            source_by_id[row_id] = row

    for key_columns, nulls_are_distinct in _unique_key_definitions(model):
        key_description = ", ".join(key_columns)
        source_owners: dict[tuple[Any, ...], int] = {}
        target_owners: dict[tuple[Any, ...], set[int]] = {}

        for row_id, row in source_by_id.items():
            token = _key_token(row, key_columns, nulls_are_distinct)
            if token is None:
                continue
            previous_id = source_owners.get(token)
            if previous_id is not None and previous_id != row_id:
                conflicts.add(
                    f"{table.name}: source rows conflict on key "
                    f"({key_description})."
                )
            source_owners[token] = row_id

        for row in target_rows:
            token = _key_token(row, key_columns, nulls_are_distinct)
            if token is not None:
                target_owners.setdefault(token, set()).add(row["id"])

        for token, source_id in source_owners.items():
            target_ids = target_owners.get(token, set())
            if any(target_id != source_id for target_id in target_ids):
                conflicts.add(
                    f"{table.name}: target conflicts on key "
                    f"({key_description}) with a different primary key."
                )

    rows_to_insert = []
    matching_rows = 0
    for row_id, source_row in source_by_id.items():
        target_row = target_by_id.get(row_id)
        if target_row is None:
            rows_to_insert.append(source_row)
        elif _rows_equal(model, source_row, target_row):
            matching_rows += 1
        else:
            conflicts.add(
                f"{table.name}: primary key id={row_id} exists with "
                "different modeled values."
            )

    all_ids = set(target_by_id) | set(source_by_id)
    plan = TablePlan(
        model=model,
        source_rows=source_rows,
        rows_to_insert=rows_to_insert,
        matching_rows=matching_rows,
        target_rows_before=len(target_rows),
        final_min_id=min(all_ids) if all_ids else None,
        final_max_id=max(all_ids) if all_ids else None,
    )
    return plan, sorted(conflicts)


def _postgres_sequence(
    connection: Connection,
    model: type,
) -> tuple[str, str, int]:
    sequence_name = connection.execute(
        text("SELECT pg_get_serial_sequence(:table_name, 'id')"),
        {"table_name": model.__table__.name},
    ).scalar_one_or_none()
    if sequence_name is None:
        raise MigrationError(
            f"Target table {model.__table__.name} has no sequence for id."
        )

    details = connection.execute(
        text(
            """
            SELECT namespace.nspname, sequence.relname, settings.seqincrement
            FROM pg_class AS sequence
            JOIN pg_namespace AS namespace
              ON namespace.oid = sequence.relnamespace
            JOIN pg_sequence AS settings
              ON settings.seqrelid = sequence.oid
            WHERE sequence.oid = CAST(:sequence_name AS regclass)
            """
        ),
        {"sequence_name": sequence_name},
    ).one_or_none()
    if details is None:
        raise MigrationError(
            f"Target table {model.__table__.name} has an invalid id sequence."
        )
    schema_name, sequence_relname, increment = details
    if increment <= 0:
        raise MigrationError(
            f"Target table {model.__table__.name} has a non-increasing id sequence."
        )
    return schema_name, sequence_relname, increment


def _validate_postgres_sequences(connection: Connection) -> None:
    for model in _get_models():
        _postgres_sequence(connection, model)


def _sequence_restart_value(
    max_id: int,
    last_value: int,
    is_called: bool,
    increment: int,
) -> int:
    next_after_sequence = last_value + increment if is_called else last_value
    return max(next_after_sequence, max_id + increment)


def _synchronize_postgres_sequences(connection: Connection) -> None:
    preparer = connection.dialect.identifier_preparer
    for model in _get_models():
        table = model.__table__
        max_id = connection.execute(
            select(func.max(table.c.id))
        ).scalar_one()
        if max_id is None:
            continue

        schema_name, sequence_name, increment = _postgres_sequence(
            connection,
            model,
        )
        qualified_sequence = (
            f"{preparer.quote_schema(schema_name)}."
            f"{preparer.quote(sequence_name)}"
        )
        last_value, is_called = connection.exec_driver_sql(
            f"SELECT last_value, is_called FROM {qualified_sequence}"
        ).one()
        restart_with = _sequence_restart_value(
            max_id,
            last_value,
            is_called,
            increment,
        )
        connection.exec_driver_sql(
            f"ALTER SEQUENCE {qualified_sequence} RESTART WITH {restart_with}"
        )


def _lock_target_tables(connection: Connection) -> None:
    preparer = connection.dialect.identifier_preparer
    table_names = ", ".join(
        preparer.format_table(model.__table__) for model in _get_models()
    )
    connection.exec_driver_sql(
        f"LOCK TABLE {table_names} IN SHARE ROW EXCLUSIVE MODE"
    )


def _verify_table(
    connection: Connection,
    plan: TablePlan,
) -> None:
    table = plan.model.__table__
    verification, conflicts = _plan_table(
        connection,
        plan.model,
        plan.source_rows,
    )
    if conflicts:
        raise MigrationConflict(conflicts)
    if verification.rows_to_insert:
        raise MigrationError(
            f"Verification found missing rows in {table.name}."
        )
    if verification.matching_rows != len(plan.source_rows):
        raise MigrationError(
            f"Verification found unmatched rows in {table.name}."
        )

    count, minimum_id, maximum_id = connection.execute(
        select(
            func.count(table.c.id),
            func.min(table.c.id),
            func.max(table.c.id),
        )
    ).one()
    if count != plan.final_rows:
        raise MigrationError(
            f"Final row count verification failed for {table.name}."
        )
    if minimum_id != plan.final_min_id or maximum_id != plan.final_max_id:
        raise MigrationError(
            f"Final ID range verification failed for {table.name}."
        )


def migrate_data(
    source_engine: Engine,
    target_engine: Engine,
    *,
    dry_run: bool,
) -> list[TablePlan]:
    models = _get_models()
    source_rows = _read_source_rows(source_engine)

    if dry_run:
        with target_engine.connect() as connection:
            with connection.begin():
                if target_engine.dialect.name == "postgresql":
                    connection.exec_driver_sql("SET TRANSACTION READ ONLY")
                    _validate_postgres_sequences(connection)
                _validate_target_schema(connection)
                plans = []
                conflicts = []
                for model in models:
                    plan, table_conflicts = _plan_table(
                        connection,
                        model,
                        source_rows[model],
                    )
                    plans.append(plan)
                    conflicts.extend(table_conflicts)
                if conflicts:
                    raise MigrationConflict(conflicts)
                return plans

    with target_engine.begin() as connection:
        _validate_target_schema(connection)
        if target_engine.dialect.name == "postgresql":
            _lock_target_tables(connection)
            _validate_postgres_sequences(connection)

        plans = []
        conflicts = []
        for model in models:
            plan, table_conflicts = _plan_table(
                connection,
                model,
                source_rows[model],
            )
            plans.append(plan)
            conflicts.extend(table_conflicts)
        if conflicts:
            raise MigrationConflict(conflicts)

        for plan in plans:
            if plan.rows_to_insert:
                connection.execute(
                    plan.model.__table__.insert(),
                    plan.rows_to_insert,
                )

        for plan in plans:
            _verify_table(connection, plan)
        if target_engine.dialect.name == "postgresql":
            _synchronize_postgres_sequences(connection)

    return plans


def _print_plans(plans: list[TablePlan], *, dry_run: bool) -> None:
    if dry_run:
        print("DRY RUN: no target data was written.")
    for plan in plans:
        id_range = (
            f"{plan.final_min_id}..{plan.final_max_id}"
            if plan.final_min_id is not None
            else "empty"
        )
        print(
            f"{plan.table_name}: source={len(plan.source_rows)}, "
            f"target_before={plan.target_rows_before}, "
            f"matching={plan.matching_rows}, "
            f"to_insert={len(plan.rows_to_insert)}, "
            f"final={plan.final_rows}, id_range={id_range}"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Copy modeled rows from local SQLite to configured PostgreSQL."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--dry-run",
        dest="dry_run",
        action="store_true",
        help="Preflight and report rows without writing (default).",
    )
    mode.add_argument(
        "--apply",
        dest="dry_run",
        action="store_false",
        help="Apply the migration; PostgreSQL DATABASE_URL is required.",
    )
    parser.set_defaults(dry_run=True)
    args = parser.parse_args(argv)

    source_engine = None
    try:
        from app.database.connection import engine as target_engine

        if target_engine.dialect.name != "postgresql":
            print(
                "Migration refused: DATABASE_URL must select PostgreSQL. "
                "No connection details were displayed."
            )
            return 2

        source_engine = create_read_only_source_engine()
        plans = migrate_data(
            source_engine,
            target_engine,
            dry_run=args.dry_run,
        )
    except MigrationConflict as error:
        print("Migration aborted: conflicting records were found.")
        for conflict in error.conflicts[:20]:
            print(f"- {conflict}")
        remaining = len(error.conflicts) - 20
        if remaining > 0:
            print(f"- {remaining} additional conflicts omitted.")
        return 2
    except MigrationError as error:
        print(f"Migration aborted: {error}")
        return 2
    except (ImportError, SQLAlchemyError) as error:
        print(
            "Migration aborted due to a database error "
            f"({type(error).__name__}); details were omitted."
        )
        return 2
    except (OSError, ValueError) as error:
        print(
            f"Migration aborted ({type(error).__name__}); details were omitted."
        )
        return 2
    finally:
        if source_engine is not None:
            source_engine.dispose()

    _print_plans(plans, dry_run=args.dry_run)
    if not args.dry_run:
        print("Data copy and PostgreSQL sequence synchronization completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
