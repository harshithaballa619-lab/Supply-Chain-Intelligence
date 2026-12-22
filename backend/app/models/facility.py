
from sqlalchemy import Column, Integer, String, Float
from app.database.connection import Base


class Facility(Base):
    __tablename__ = "facilities"

    id = Column(Integer, primary_key=True, index=True)

    os_id = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=True)
    address = Column(String, nullable=True)

    country_code = Column(String, nullable=True)
    country_name = Column(String, nullable=True)

    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    sector = Column(String, nullable=True)
    parent_company = Column(String, nullable=True)

    facility_type = Column(String, nullable=True)
    processing_type = Column(String, nullable=True)
    product_type = Column(String, nullable=True)

    gleif_site_lei = Column(String, nullable=True)
    gleif_site_legal_name = Column(String, nullable=True)

    gleif_parent_lei = Column(String, nullable=True)
    gleif_parent_legal_name = Column(String, nullable=True)
