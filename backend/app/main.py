"""
FastAPI application entry point.   Run from backend/:   uvicorn app.main:app --reload
Then open http://127.0.0.1:8000/docs  -> interactive API documentation, generated for free.
"""
import asyncio
import os
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.fake_extractor import run_fake_extractor
from app.ml.predict import MODEL_DIR, FilterHealthPredictor
from app.routers import health, readings


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- start-up ---
    if not (MODEL_DIR / "filter_life_rf.joblib").exists():
        raise RuntimeError("Trained models not found. Run:  python -m app.ml.train")
    Base.metadata.create_all(engine)              # create tables if missing (Alembic migrations come later)
    app.state.predictor = FilterHealthPredictor()  # load models ONCE
    task = None
    if os.getenv("FAKE_EXTRACTOR", "1") == "1":
        task = asyncio.create_task(run_fake_extractor(app.state.predictor))
    yield
    # --- shut-down ---
    if task:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


app = FastAPI(title="Smart Dust Extractor", version="0.1.0", lifespan=lifespan)

# CORS: browsers block a frontend on one address from calling an API on another unless the API
# explicitly allows it. 5173 is Vite's default dev address.
origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"])

app.include_router(readings.router)
app.include_router(health.router)


@app.get("/healthz", tags=["meta"])
def healthz():
    """Hosting platforms (Render) ping this to check the service is alive."""
    return {"status": "ok"}