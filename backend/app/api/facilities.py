
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import SessionLocal
from app.models.facility import Facility

router = APIRouter(
    prefix="/api/facilities",
    tags=["Facilities"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/")
def get_facilities(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    facilities = (
        db.query(Facility)
        .offset(skip)
        .limit(min(limit, 500))
        .all()
    )

    return {
        "total_returned": len(facilities),
        "facilities": [
            {
                "os_id": f.os_id,
                "name": f.name,
                "address": f.address,
                "country_code": f.country_code,
                "country_name": f.country_name,
                "latitude": f.latitude,
                "longitude": f.longitude,
                "facility_type": f.facility_type,
                "processing_type": f.processing_type,
                "product_type": f.product_type,
                "parent_company": f.parent_company,
                "gleif_site_lei": f.gleif_site_lei,
                "gleif_parent_lei": f.gleif_parent_lei
            }
            for f in facilities
        ]
    }
