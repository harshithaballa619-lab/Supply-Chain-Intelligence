
from app.database.connection import Base, engine, SessionLocal
from app.models.trade_flow import TradeFlow
from app.ingestion.connectors.comtrade.client import get_trade_data


def _is_missing_key(value):
    return value is None or (isinstance(value, str) and not value.strip())


def import_trade():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        records = get_trade_data()

        imported = 0
        skipped_existing = 0
        skipped_duplicates = 0
        skipped_invalid = 0
        seen_keys = set()

        for record in records:
            raw_key = (
                record.get("reporterCode"),
                record.get("partnerCode"),
                record.get("refYear"),
                record.get("flowCode"),
                record.get("cmdCode"),
            )
            if any(_is_missing_key(value) for value in raw_key):
                skipped_invalid += 1
                continue

            try:
                reporter_code, partner_code, year = (
                    int(raw_key[0]),
                    int(raw_key[1]),
                    int(raw_key[2]),
                )
                if any(
                    isinstance(value, float) and not value.is_integer()
                    for value in raw_key[:3]
                ):
                    skipped_invalid += 1
                    continue
            except (TypeError, ValueError, OverflowError):
                skipped_invalid += 1
                continue

            flow_code = str(raw_key[3])
            product_code = str(raw_key[4])
            import_key = (
                reporter_code,
                partner_code,
                year,
                flow_code,
                product_code,
            )

            if import_key in seen_keys:
                skipped_duplicates += 1
                continue
            seen_keys.add(import_key)

            flow_description = record.get("flowDesc")
            if _is_missing_key(flow_description):
                flow_description = flow_code

            existing = (
                db.query(TradeFlow)
                .filter_by(
                    reporter_code=reporter_code,
                    partner_code=partner_code,
                    year=year,
                    product_code=product_code,
                )
                .filter(TradeFlow.flow.in_((flow_code, str(flow_description))))
                .first()
            )

            if existing:
                skipped_existing += 1
                continue

            trade = TradeFlow(
                reporter_code=reporter_code,
                reporter_country=record["reporterDesc"],
                partner_code=partner_code,
                partner_country=record["partnerDesc"],
                year=year,
                flow=flow_description,
                product_code=product_code,
                product_description=record.get("cmdDesc"),
                trade_value_usd=record.get("primaryValue"),
                quantity=record.get("qty"),
                quantity_unit=record.get("qtyUnitAbbr")
            )

            db.add(trade)
            imported += 1

        db.commit()

        print("Trade import completed!")
        print("Records imported:", imported)
        print("Records skipped (already in database):", skipped_existing)
        print("Duplicate records skipped (batch):", skipped_duplicates)
        print("Records skipped (missing or invalid key fields):", skipped_invalid)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    import_trade()
