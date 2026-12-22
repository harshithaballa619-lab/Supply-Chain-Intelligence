
from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func

from app.database.connection import Base


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String, nullable=False, index=True)
    legal_name = Column(String, nullable=True)

    lei = Column(String, unique=True, index=True, nullable=True)

    country_code = Column(String, nullable=True)
    country_name = Column(String, nullable=True)

    website = Column(String, nullable=True)

    data_source = Column(String, nullable=False, default="GLEIF")

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
