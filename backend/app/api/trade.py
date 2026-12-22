
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import SessionLocal
from app.models.trade_flow import TradeFlow

router = APIRouter(
    prefix="/api/trade",
    tags=["Trade Intelligence"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/")
def get_trade_flows(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    records = (
        db.query(TradeFlow)
        .offset(skip)
        .limit(min(limit, 500))
        .all()
    )

    return {
        "total_returned": len(records),
        "trade_flows": [
            {
                "reporter_country": r.reporter_country,
                "partner_country": r.partner_country,
                "year": r.year,
                "flow": r.flow,
                "product_code": r.product_code,
                "product_description": r.product_description,
                "trade_value_usd": r.trade_value_usd,
                "quantity": r.quantity,
                "quantity_unit": r.quantity_unit,
                "data_source": r.data_source
            }
            for r in records
        ]
    }
