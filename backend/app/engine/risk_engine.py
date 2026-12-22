
from sqlalchemy.orm import Session

from app.models.trade_flow import TradeFlow


def analyze_trade_dependencies(db: Session):

    records = db.query(TradeFlow).all()

    insights = []

    for record in records:

        trade_value = record.trade_value_usd

        if trade_value is None:
            indicator = "Unknown"
        elif trade_value >= 100_000_000_000:
            indicator = "High trade value"
        elif trade_value >= 10_000_000_000:
            indicator = "Moderate trade value"
        else:
            indicator = "Lower trade value"

        insights.append({
            "reporter_country": record.reporter_country,
            "partner_country": record.partner_country,
            "product": record.product_description,
            "year": record.year,
            "trade_value_usd": trade_value,
            "indicator": indicator,
            "data_source": record.data_source,
            "interpretation": (
                "Aggregate trade value indicator only. "
                "Not a verified company supplier relationship "
                "or a complete dependency risk score."
            )
        })

    return insights
