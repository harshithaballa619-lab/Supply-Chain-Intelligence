
import pandas as pd

from app.database.connection import Base, engine, SessionLocal
from app.models.facility import Facility


CSV_PATH = "data/raw/opensupplyhub/facilities.csv"


def import_facilities():
    print("Reading Open Supply Hub dataset...")

    df = pd.read_csv(CSV_PATH, low_memory=False)

    print(f"Found {len(df)} records.")

    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    imported = 0
    skipped = 0

    try:
        for _, row in df.iterrows():

            os_id = row.get("os_id")

            if pd.isna(os_id) or not str(os_id).strip():
                skipped += 1
                continue

            existing = db.query(Facility).filter_by(
                os_id=str(os_id)
            ).first()

            if existing:
                skipped += 1
                continue

            def clean(value):
                return None if pd.isna(value) else str(value)

            facility = Facility(
                os_id=str(os_id),
                name=clean(row.get("name")),
                address=clean(row.get("address")),
                country_code=clean(row.get("country_code")),
                country_name=clean(row.get("country_name")),
                latitude=None if pd.isna(row.get("lat")) else float(row.get("lat")),
                longitude=None if pd.isna(row.get("lng")) else float(row.get("lng")),
                sector=clean(row.get("sector")),
                parent_company=clean(row.get("parent_company")),
                facility_type=clean(row.get("facility_type")),
                processing_type=clean(row.get("processing_type")),
                product_type=clean(row.get("product_type")),
                gleif_site_lei=clean(row.get("gleif_lei.site_lei")),
                gleif_site_legal_name=clean(row.get("gleif_lei.site_legal_name")),
                gleif_parent_lei=clean(row.get("gleif_lei.parent_1_lei")),
                gleif_parent_legal_name=clean(row.get("gleif_lei.parent_1_legal_name"))
            )

            db.add(facility)
            imported += 1

            if imported % 100 == 0:
                db.commit()
                print(f"Imported {imported} facilities...")

        db.commit()

        print("\nImport completed!")
        print(f"Imported: {imported}")
        print(f"Skipped: {skipped}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    import_facilities()
