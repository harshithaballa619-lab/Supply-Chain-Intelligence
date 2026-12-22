
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import SessionLocal
from app.engine.risk_engine import analyze_trade_dependencies

router = APIRouter(
    prefix="/api/risk",
    tags=["Risk Intelligence"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/trade-dependencies")
def get_trade_risk(db: Session = Depends(get_db)):
    insights = analyze_trade_dependencies(db)

    return {
        "total_insights": len(insights),
        "insights": insights
    }
