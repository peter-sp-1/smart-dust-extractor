"""
Database TABLES (SQLAlchemy). Not the same as schemas.py, which describes API JSON.
"""
from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ReadingRow(Base):
    __tablename__ = "readings"

    id: Mapped[int] = mapped_column(primary_key=True)
    extractor_id: Mapped[str] = mapped_column(String(64), index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime)  # stored as naive UTC
    pm25_out: Mapped[float]
    pm10_out: Mapped[float]
    diff_pressure: Mapped[float]
    airflow: Mapped[float]
    vibration: Mapped[float]
    temperature: Mapped[float]
    # Single-reading anomaly flag. NULL during a new filter's 48 h warm-up, because the model
    # was never trained on that phase and would flag almost everything.
    is_anomalous: Mapped[bool | None] = mapped_column(default=None)


class FilterChange(Base):
    """'The filter was replaced right after reading #N.' History before N is ignored afterwards.

    We mark the boundary by reading id, not by time, so it works even when the simulated
    clock runs faster than the real one.
    """
    __tablename__ = "filter_changes"

    id: Mapped[int] = mapped_column(primary_key=True)
    extractor_id: Mapped[str] = mapped_column(String(64), index=True)
    after_reading_id: Mapped[int]