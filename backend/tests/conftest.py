"""Runs before any test: point the app at a throw-away database and switch the fake extractor off."""
import os
import tempfile
from pathlib import Path

import pytest

_tmp = tempfile.mkdtemp()
# setdefault: CI sets DATABASE_URL to a real PostgreSQL service, locally we use a throw-away SQLite file
os.environ.setdefault("DATABASE_URL", f"sqlite:///{Path(_tmp, 'test.db').as_posix()}")
os.environ["FAKE_EXTRACTOR"] = "0"


@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient
    from app.ml.predict import MODEL_DIR

    if not (MODEL_DIR / "filter_life_rf.joblib").exists():
        pytest.skip("Models missing. Run:  python -m app.ml.train")
    from app.main import app

    with TestClient(app) as c:      # `with` runs the start-up code (loads the models)
        yield c