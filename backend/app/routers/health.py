from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.dependencies import get_predictor
from app.ml.predict import MIN_READINGS, FilterHealthPredictor
from app.schemas import Alert, HealthReport
from app.services.monitoring import evaluate

router = APIRouter(prefix="/extractors", tags=["extractors"])


def _require_known(db: Session, extractor_id: str) -> None:
    if not crud.extractor_exists(db, extractor_id):
        raise HTTPException(status_code=404, detail=f"No readings yet for extractor '{extractor_id}'")


@router.get("", response_model=list[str])
def list_extractors(db: Session = Depends(get_db)):
    return crud.list_extractors(db)


@router.get("/{extractor_id}/health", response_model=HealthReport)
def get_health(extractor_id: str, db: Session = Depends(get_db),
               predictor: FilterHealthPredictor = Depends(get_predictor)):
    _require_known(db, extractor_id)
    report, _ = evaluate(db, predictor, extractor_id)
    if report is None:
        # 409 Conflict: "the resource isn't in a state where this can be answered yet".
        raise HTTPException(status_code=409, detail={
            "message": "Collecting data: the filter needs about 48 h of readings before predictions start",
            "readings": crud.count_current(db, extractor_id),
            "needed": MIN_READINGS,
        })
    return report


@router.get("/{extractor_id}/alerts", response_model=list[Alert])
def get_alerts(extractor_id: str, db: Session = Depends(get_db),
               predictor: FilterHealthPredictor = Depends(get_predictor)):
    """Alerts that are active RIGHT NOW (computed from the latest data, not stored history)."""
    _require_known(db, extractor_id)
    return evaluate(db, predictor, extractor_id)[1]


@router.post("/{extractor_id}/filter-replaced")
def filter_replaced(extractor_id: str, db: Session = Depends(get_db)):
    """Tell the system a new filter was installed, so old readings stop counting."""
    _require_known(db, extractor_id)
    crud.mark_filter_replaced(db, extractor_id)
    return {"status": "ok"}