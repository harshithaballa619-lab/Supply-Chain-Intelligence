import importlib

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.trade_flow import TradeFlow


@pytest.fixture
def import_context(monkeypatch):
    importer = importlib.import_module("app.ingestion.pipelines.import_trade")
    test_engine = create_engine("sqlite:///:memory:")
    importer.Base.metadata.create_all(bind=test_engine)
    test_session = sessionmaker(bind=test_engine, autoflush=False)

    monkeypatch.setattr(importer, "engine", test_engine)
    monkeypatch.setattr(importer, "SessionLocal", test_session)
    monkeypatch.setattr(importer, "get_trade_data", lambda: [])

    yield importer, test_session

    test_engine.dispose()


def trade_record(**overrides):
    record = {
        "reporterCode": 156,
        "reporterDesc": "China",
        "partnerCode": 0,
        "partnerDesc": "World",
        "refYear": 2024,
        "flowCode": "M",
        "flowDesc": "Import",
        "cmdCode": "854231",
        "cmdDesc": "Electronic integrated circuits",
        "primaryValue": 1000,
        "qty": 10,
        "qtyUnitAbbr": "N",
    }
    record.update(overrides)
    return record


def test_skips_duplicate_records_in_the_same_batch(
    import_context, monkeypatch, capsys
):
    importer, test_session = import_context
    record = trade_record()
    monkeypatch.setattr(importer, "get_trade_data", lambda: [record, record.copy()])

    importer.import_trade()

    with test_session() as db:
        rows = db.query(TradeFlow).all()

    output = capsys.readouterr().out
    assert len(rows) == 1
    assert "Records imported: 1" in output
    assert "Duplicate records skipped (batch): 1" in output


def test_skips_existing_record_without_overwriting_it(
    import_context, monkeypatch, capsys
):
    importer, test_session = import_context
    with test_session() as db:
        db.add(
            TradeFlow(
                reporter_code=156,
                reporter_country="Original reporter",
                partner_code=0,
                partner_country="World",
                year=2024,
                flow="Import",
                product_code="854231",
                product_description="Original description",
                trade_value_usd=500,
            )
        )
        db.commit()

    monkeypatch.setattr(
        importer,
        "get_trade_data",
        lambda: [trade_record(reporterDesc="Changed reporter", primaryValue=9999)],
    )

    importer.import_trade()

    with test_session() as db:
        rows = db.query(TradeFlow).all()

    assert len(rows) == 1
    assert rows[0].reporter_country == "Original reporter"
    assert rows[0].trade_value_usd == 500
    assert "Records skipped (already in database): 1" in capsys.readouterr().out


@pytest.mark.parametrize(
    "missing_field",
    ["reporterCode", "partnerCode", "refYear", "flowCode", "cmdCode"],
)
def test_skips_records_with_missing_key_fields(
    import_context, monkeypatch, missing_field, capsys
):
    importer, test_session = import_context
    record = trade_record()
    record[missing_field] = None
    monkeypatch.setattr(importer, "get_trade_data", lambda: [record])

    importer.import_trade()

    with test_session() as db:
        assert db.query(TradeFlow).count() == 0

    assert (
        "Records skipped (missing or invalid key fields): 1"
        in capsys.readouterr().out
    )
