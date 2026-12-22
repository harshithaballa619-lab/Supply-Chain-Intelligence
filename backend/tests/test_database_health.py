import json
from types import SimpleNamespace
from unittest.mock import MagicMock

from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

import main


def _mock_engine(host, dialect="postgresql"):
    connection = MagicMock()
    connection.execute.return_value.scalar_one.return_value = 1
    engine = MagicMock()
    engine.dialect = SimpleNamespace(name=dialect)
    engine.url = SimpleNamespace(host=host)
    engine.connect.return_value.__enter__.return_value = connection
    return engine, connection


def test_database_health_reports_dialect_neon_host_and_select_result(monkeypatch):
    engine, connection = _mock_engine("ep-example.neon.tech")
    monkeypatch.setattr(main, "engine", engine)

    result = main.database_health()

    assert result == {
        "dialect": "postgresql",
        "neon_endpoint": True,
        "select_1": True,
    }
    connection.execute.assert_called_once()
    assert str(connection.execute.call_args.args[0]) == "SELECT 1"


def test_database_health_returns_503_without_exposing_connection_error(
    monkeypatch,
):
    engine, connection = _mock_engine(None, dialect="sqlite")
    connection.execute.side_effect = SQLAlchemyError(
        "sensitive-diagnostic-marker"
    )
    monkeypatch.setattr(main, "engine", engine)

    response = main.database_health()

    assert isinstance(response, JSONResponse)
    assert response.status_code == 503
    assert json.loads(response.body) == {
        "dialect": "sqlite",
        "neon_endpoint": False,
        "select_1": False,
    }
    assert b"sensitive-diagnostic-marker" not in response.body
