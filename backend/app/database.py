"""
Database connection. SQLite for development, PostgreSQL later by changing ONE environment variable:
    DATABASE_URL=postgresql://user:pass@host/dbname
"""
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./dust.db")
# Hosts hand out "postgres://" or "postgresql://" URLs. For the latter SQLAlchemy would pick
# the older psycopg2 driver, but we install psycopg (v3), so name the driver explicitly.
for _prefix in ("postgres://", "postgresql://"):
    if DATABASE_URL.startswith(_prefix):
        DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len(_prefix):]
        break

# SQLite insists on one thread per connection by default; FastAPI uses a thread pool.
_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=_connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Every table class inherits from this."""


def get_db():
    """FastAPI dependency: give each request its own session, always close it afterwards."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()