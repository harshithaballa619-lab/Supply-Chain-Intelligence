from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.engine.risk_engine import analyze_trade_dependencies


@pytest.mark.parametrize(
    ("trade_value", "expected_indicator"),
    [
        (None, "Unknown"),
        (0, "Lower trade value"),
        (9_999_999_999, "Lower trade value"),
        (50_000_000_000, "Moderate trade value"),
        (100_000_000_000, "High trade value"),
    ],
)
def test_trade_value_indicator_handles_missing_and_threshold_values(
    trade_value, expected_indicator
):
    record = SimpleNamespace(
        trade_value_usd=trade_value,
        reporter_country="China",
        partner_country="World",
        product_description="Example product",
        year=2024,
        data_source="UN Comtrade",
    )
    db = Mock()
    db.query.return_value.all.return_value = [record]

    insight = analyze_trade_dependencies(db)[0]

    assert insight["indicator"] == expected_indicator
    assert insight["trade_value_usd"] == trade_value
    assert set(insight) == {
        "reporter_country",
        "partner_country",
        "product",
        "year",
        "trade_value_usd",
        "indicator",
        "data_source",
        "interpretation",
    }
