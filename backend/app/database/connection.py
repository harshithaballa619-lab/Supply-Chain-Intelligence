
import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent
DATABASE_PATH = BACKEND_DIR / "data" / "linkwise.db"

DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(PROJECT_ROOT / ".env.local")


def _resolve_database_url(configured_url):
    if not configured_url:
        return f"sqlite:///{DATABASE_PATH.as_posix()}"
    if configured_url.startswith("postgres://"):
        return "postgresql+psycopg://" + configured_url[len("postgres://"):]
    if configured_url.startswith("postgresql://"):
        return "postgresql+psycopg://" + configured_url[len("postgresql://"):]
    return configured_url


DATABASE_URL = _resolve_database_url(os.getenv("DATABASE_URL"))
connect_args = (
    {"check_same_thread": False}
    if DATABASE_URL.startswith("sqlite:")
    else {}
)

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()
