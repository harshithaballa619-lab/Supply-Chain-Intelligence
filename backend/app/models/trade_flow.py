
from sqlalchemy import Column, Integer, String, Float

from app.database.connection import Base


class TradeFlow(Base):
    __tablename__ = "trade_flows"

    id = Column(Integer, primary_key=True, index=True)

    reporter_code = Column(Integer, nullable=False)
    reporter_country = Column(String, nullable=False)

    partner_code = Column(Integer, nullable=True)
    partner_country = Column(String, nullable=True)

    year = Column(Integer, nullable=False)
    flow = Column(String, nullable=False)

    product_code = Column(String, nullable=False)
    product_description = Column(String, nullable=True)

    trade_value_usd = Column(Float, nullable=True)
    quantity = Column(Float, nullable=True)
    quantity_unit = Column(String, nullable=True)

    data_source = Column(String, default="UN Comtrade")
