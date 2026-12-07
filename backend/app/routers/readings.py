from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.dependencies import get_predictor
from app.ml.predict import FilterHealthPredictor
from app.schemas import SensorReading
from app.services.ingestion import ingest_reading

router = APIRouter(tags=["readings"])


# `def`, not `async def`: these functions do blocking database work, so FastAPI runs them in a
# thread pool instead of freezing the event loop.
@router.post("/readings", response_model=SensorReading, status_code=201)
def create_reading(reading: SensorReading, db: Session = Depends(get_db),
                   predictor: FilterHealthPredictor = Depends(get_predictor)):
    """Real hardware (or the fake extractor) posts one reading here. Invalid data -> 422."""
    ingest_reading(db, reading, predictor)
    return reading


@router.get("/readings/{extractor_id}", response_model=list[SensorReading])
def list_readings(extractor_id: str, limit: int = Query(288, ge=1, le=5000), db: Session = Depends(get_db)):
    """The latest readings of the current filter, oldest first. Handy for charts (288 = 24 h)."""
    return crud.recent_readings(db, extractor_id, limit)