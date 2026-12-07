"""
A background 'virtual extractor' so the dashboard has live data without hardware.

It runs the simulator and feeds readings through the SAME ingestion code the real API uses.
Time is accelerated: one reading (= 5 simulated minutes) every FAKE_INTERVAL_SECONDS.
When a simulated filter reaches its limit, it is 'replaced' and a new one starts.
"""
import asyncio
import logging
import os
import random
from datetime import datetime, timedelta, timezone

from app import crud
from app.database import SessionLocal
from app.schemas import SensorReading
from app.services.ingestion import ingest_reading
from app.simulator import ExtractorConfig, simulate_filter_life

log = logging.getLogger("fake_extractor")

EXTRACTOR_ID = "extractor-01"
PREFILL = 600                                   # >576, so predictions work right away
INTERVAL = float(os.getenv("FAKE_INTERVAL_SECONDS", "0.5"))


def _ingest(readings: list[SensorReading], predictor, new_filter: bool = False) -> None:
    with SessionLocal() as db:
        if new_filter:
            crud.mark_filter_replaced(db, EXTRACTOR_ID)
        for r in readings:
            ingest_reading(db, r, predictor, commit=False)
        db.commit()


async def run_fake_extractor(predictor) -> None:
    cfg = ExtractorConfig()
    step = timedelta(minutes=cfg.sample_minutes)
    clock = datetime.now(timezone.utc).replace(tzinfo=None) - step * PREFILL   # simulated clock
    first_filter = True
    try:
        while True:
            # simulate_filter_life is CPU work (~1-2 s): run it in a thread so the API stays responsive
            life = await asyncio.to_thread(simulate_filter_life, cfg, random.randrange(10**6), True)
            readings = []
            for row in life.itertuples():
                readings.append(SensorReading(
                    extractor_id=EXTRACTOR_ID, timestamp=clock,
                    pm25_out=row.pm25_out, pm10_out=row.pm10_out, diff_pressure=row.diff_pressure,
                    airflow=row.airflow, vibration=row.vibration, temperature=row.temperature))
                clock += step

            prefill = PREFILL if first_filter else 0
            await asyncio.to_thread(_ingest, readings[:prefill], predictor, True)
            for r in readings[prefill:]:
                await asyncio.to_thread(_ingest, [r], predictor)
                await asyncio.sleep(INTERVAL)
            first_filter = False
            log.info("Simulated filter reached its limit; installing a new one")
    except asyncio.CancelledError:
        raise
    except Exception:
        log.exception("Fake extractor stopped")