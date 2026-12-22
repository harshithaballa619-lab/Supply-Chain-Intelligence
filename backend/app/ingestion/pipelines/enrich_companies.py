
import time

from app.database.connection import SessionLocal
from app.models.company import Company
from app.models.facility import Facility
from app.ingestion.connectors.gleif.client import search_company


def normalize_name(name):
    return " ".join(str(name).upper().split()).strip()


def get_unique_company_names(db):
    rows = (
        db.query(Facility.parent_company)
        .filter(Facility.parent_company.isnot(None))
        .all()
    )

    names = set()

    for (value,) in rows:
        for part in str(value).split("|"):
            cleaned = part.strip()

            if cleaned:
                names.add(cleaned)

    return sorted(names)


def enrich_companies():
    db = SessionLocal()

    added = 0
    needs_review = 0
    already_stored = 0

    try:
        names = get_unique_company_names(db)

        print(f"Found {len(names)} individual company names.")

        for name in names:

            existing = db.query(Company).filter(
                Company.name == name
            ).first()

            if existing:
                already_stored += 1
                continue

            results = search_company(name)

            exact_matches = [
                item for item in results
                if item.get("legal_name")
                and normalize_name(item["legal_name"]) == normalize_name(name)
            ]

            if len(exact_matches) == 1:
                match = exact_matches[0]

                company = Company(
                    name=name,
                    legal_name=match["legal_name"],
                    lei=match["lei"],
                    country_code=match["country_code"],
                    data_source="GLEIF"
                )

                db.add(company)
                db.commit()

                added += 1
                print(f"Matched: {name}")

            else:
                needs_review += 1
                print(f"Needs review: {name}")

            time.sleep(0.2)

        print("\nGLEIF enrichment completed.")
        print(f"Companies added: {added}")
        print(f"Already stored: {already_stored}")
        print(f"Needs review: {needs_review}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    enrich_companies()
