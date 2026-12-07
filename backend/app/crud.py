"""
Every database query lives here (CRUD = create, read, update, delete). Routers and services
call these functions and never write SQL themselves, which keeps the rest of the code simple.
"""
from datetime import timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import FilterChange, ReadingRow
from app.schemas import SensorReading


def _boundary_id(db: Session, extractor_id: str) -> int:
    """Readings with id <= this belong to a previous filter."""
    stmt = select(func.max(FilterChange.after_reading_id)).where(FilterChange.extractor_id == extractor_id)
    return db.execute(stmt).scalar() or 0


def _current_filter(extractor_id: str, boundary: int):
    return (ReadingRow.extractor_id == extractor_id) & (ReadingRow.id > boundary)


def extractor_exists(db: Session, extractor_id: str) -> bool:
    stmt = select(ReadingRow.id).where(ReadingRow.extractor_id == extractor_id).limit(1)
    return db.execute(stmt).first() is not None


def list_extractors(db: Session) -> list[str]:
    return list(db.execute(select(ReadingRow.extractor_id).distinct().order_by(ReadingRow.extractor_id)).scalars())


def count_current(db: Session, extractor_id: str) -> int:
    """How many readings the CURRENT filter has accumulated."""
    boundary = _boundary_id(db, extractor_id)
    stmt = select(func.count()).select_from(ReadingRow).where(_current_filter(extractor_id, boundary))
    return db.execute(stmt).scalar() or 0


def add_reading(db: Session, reading: SensorReading, is_anomalous: bool | None, commit: bool = True) -> None:
    data = reading.model_dump()
    ts = data["timestamp"]
    if ts.tzinfo is not None:                      # normalise to naive UTC so everything compares
        data["timestamp"] = ts.astimezone(timezone.utc).replace(tzinfo=None)
    db.add(ReadingRow(**data, is_anomalous=is_anomalous))
    db.flush()                                     # send the INSERT now so later queries see it
    if commit:
        db.commit()


def recent_readings(db: Session, extractor_id: str, limit: int) -> list[SensorReading]:
    """Newest `limit` readings of the current filter, returned OLDEST FIRST."""
    boundary = _boundary_id(db, extractor_id)
    stmt = (select(ReadingRow).where(_current_filter(extractor_id, boundary))
            .order_by(ReadingRow.id.desc()).limit(limit))
    rows = list(db.execute(stmt).scalars())
    rows.reverse()
    # from_attributes=True lets Pydantic read a database row (an "ORM object") directly.
    return [SensorReading.model_validate(r, from_attributes=True) for r in rows]


def recent_anomaly_flags(db: Session, extractor_id: str, limit: int) -> list[bool]:
    """Latest non-NULL anomaly flags of the current filter, oldest first."""
    boundary = _boundary_id(db, extractor_id)
    stmt = (select(ReadingRow.is_anomalous)
            .where(_current_filter(extractor_id, boundary), ReadingRow.is_anomalous.is_not(None))
            .order_by(ReadingRow.id.desc()).limit(limit))
    flags = [bool(f) for f in db.execute(stmt).scalars()]
    flags.reverse()
    return flags


def mark_filter_replaced(db: Session, extractor_id: str) -> None:
    last_id = db.execute(select(func.max(ReadingRow.id)).where(ReadingRow.extractor_id == extractor_id)).scalar() or 0
    db.add(FilterChange(extractor_id=extractor_id, after_reading_id=last_id))
    db.commit()