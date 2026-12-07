"""Store one reading, attaching its anomaly flag. Used by the API AND the fake extractor."""
from sqlalchemy.orm import Session

from app import crud
from app.ml.predict import MIN_READINGS, FilterHealthPredictor
from app.schemas import SensorReading


def ingest_reading(db: Session, reading: SensorReading, predictor: FilterHealthPredictor,
                   commit: bool = True) -> None:
    already_stored = crud.count_current(db, reading.extractor_id)
    # The anomaly model was trained only on readings from the 576th onwards (after warm-up).
    flag = predictor.flag_reading(reading) if already_stored + 1 >= MIN_READINGS else None
    crud.add_reading(db, reading, flag, commit=commit)