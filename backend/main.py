
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.facilities import router as facilities_router
from app.api.trade import router as trade_router
from app.api.risk import router as risk_router
from app.database.connection import Base, engine
# Register every table with the shared SQLAlchemy metadata before startup.
from app.models import Company, Facility, TradeFlow


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(
    title="LINKWISE Supply Chain Intelligence API",
    description="Industry-independent supply chain intelligence platform",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(facilities_router)
app.include_router(trade_router)
app.include_router(risk_router)


@app.get("/")
def home():
    return {"message": "LINKWISE API", "status": "running"}


@app.get("/health")
def health():
    return {"status": "healthy"}
