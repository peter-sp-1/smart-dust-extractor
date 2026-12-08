# Smart Dust Extractor: Monitoring and Predictive Maintenance

A full-stack system that monitors an industrial dust extractor, predicts when its filter needs replacing, detects unusual machine behaviour, and raises alerts.

It is a software rebuild of my mechanical engineering final-year project. **There is no real hardware: all sensor data is simulated** from a simple physical model of filter clogging (see [Honest limitations](#honest-limitations)). The software is built so that real sensors could replace the simulator without changing anything downstream.

<!-- Add a screenshot of the dashboard here: ![Dashboard](docs/dashboard.png) -->

## What it does

- Monitors **PM2.5 / PM10 (outlet), differential pressure across the filter, airflow, motor vibration and motor temperature**.
- **Predicts remaining filter life** (hours until the pressure drop reaches the replacement limit) with a regression model, so maintenance can be planned about 48 hours ahead.
- **Detects anomalies** such as a failing bearing or a torn filter with an Isolation Forest.
- Turns predictions into a **0-100 health score and a status** (Good / Fair / Needs Maintenance).
- Raises **alerts** for upcoming maintenance, dust above safe levels, and persistent unusual behaviour.
- Shows everything on a **live React dashboard**.

## Architecture

```mermaid
flowchart LR
    SIM[Simulator or real sensors] -->|POST /readings| API[FastAPI]
    API --> DB[(SQLite / PostgreSQL)]
    API --> ML[scikit-learn models]
    ML --> SCORE[Health score + alert rules]
    SCORE --> API
    API -->|JSON, polled every few seconds| UI[React dashboard]
```

A background "fake extractor" feeds simulated readings through the same ingestion code a real device would use.

## Tech stack

| Layer | Tools |
|---|---|
| Backend | Python, FastAPI, Pydantic, SQLAlchemy |
| ML | scikit-learn (Random Forest regression, Isolation Forest), pandas, NumPy |
| Database | SQLite (development), PostgreSQL (tests in CI, deployment) |
| Frontend | React, TypeScript, Vite, Recharts |
| Testing and DevOps | pytest, Docker, docker-compose, GitHub Actions |

## Machine learning

**1. Filter life regression.** Predicts `hours until replacement` from 14 features: current readings plus 24-hour rolling averages and 24-hour slopes of pressure, airflow, vibration and temperature. Features look backwards only, to avoid data leakage.

**2. Anomaly detection.** An Isolation Forest trained on healthy readings only. It never sees fault labels.

**Evaluation** (on 15 simulated filters held out *whole*, not split by row, so the model is tested on filters it has never seen):

| Model | Result |
|---|---|
| Baseline (always predict the average) | MAE 33.9 h |
| Linear regression | MAE 5.1 h |
| Random forest (used) | MAE 4.8 h |
| Isolation Forest | precision 0.95, recall 0.78 |

**Alert logic.** A single anomaly flag flickers (a torn filter leaks little during quiet night shifts), so an alert needs at least 30% of the last 3 hours of readings flagged. Replaying 30 simulated filters, this caught every fault with a median delay of about 0.8 h and a false-alert rate of about 0.2%. A few faults took up to about 36 h to show.

**Warm-up.** Predictions need 48 hours of history (24 h for the rolling average plus 24 h to measure its slope). Until then the API answers `409` with progress, and the dust alerts, which need no model, keep working.

## Run it locally

Requires Python 3.11+ and Node 20+.

```bash
# 1. Backend
cd backend
python -m venv .venv
source .venv/Scripts/activate        # Windows (Git Bash). Mac/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt   # runtime + test tools
python -m app.ml.train               # trains and saves the models (1-2 minutes, run once)
uvicorn app.main:app --reload        # API at http://127.0.0.1:8000, docs at /docs

# 2. Frontend (second terminal)
cd frontend
npm install
cp .env.example .env.local
npm run dev                          # dashboard at http://localhost:5173
```

The fake extractor starts automatically. A new simulated filter takes about 5 minutes to finish warming up; for faster demos use `FAKE_INTERVAL_SECONDS=0.1 uvicorn app.main:app --reload`.

**Tests** (the API tests need the trained models, so train first):

```bash
cd backend
pytest
```

### Docker (optional)

```bash
docker compose up --build            # PostgreSQL + API at http://localhost:8000
```

The backend image trains its own models while building, so nothing needs to be committed or copied in. The frontend still runs with `npm run dev`.

### Continuous integration

Every push runs three GitHub Actions jobs: backend tests against a real PostgreSQL (models are trained first), a type-checked frontend build, and a Docker image build.

### Configuration

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./dust.db` | Database connection (use a PostgreSQL URL in production) |
| `FAKE_EXTRACTOR` | `1` | Set to `0` to disable the simulated extractor (for example, once real sensors post data) |
| `FAKE_INTERVAL_SECONDS` | `0.5` | Delay between simulated readings |
| `CORS_ORIGINS` | `http://localhost:5173,http://localhost:3000` | Frontend addresses the API accepts |
| `VITE_API_URL` | `http://127.0.0.1:8000` | Backend address used by the frontend |

All safety thresholds (filter pressure limit, PM2.5 alert levels, status boundaries) are in `backend/app/config.py`.

## API

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/readings` | Submit one sensor reading (validated; `422` if invalid) |
| `GET` | `/readings/{extractor_id}?limit=288` | Recent readings of the current filter |
| `GET` | `/extractors` | List known extractors |
| `GET` | `/extractors/{id}/health` | Health score, status, predicted hours remaining (`409` while warming up) |
| `GET` | `/extractors/{id}/alerts` | Alerts active right now |
| `POST` | `/extractors/{id}/filter-replaced` | Record a filter replacement (resets the history) |
| `GET` | `/healthz` | Liveness check |

Interactive documentation is generated at `/docs`.

## Project structure

```
backend/
  app/
    main.py            application setup, start-up, CORS
    config.py          all thresholds in one place
    schemas.py         Pydantic models: the API contract
    models.py          SQLAlchemy tables
    database.py        engine and sessions
    crud.py            every database query
    simulator.py       physics-inspired sensor simulator
    fake_extractor.py  background task that feeds simulated readings
    routers/           HTTP endpoints (readings, health + alerts)
    services/          business logic: health score, alert rules, ingestion, monitoring
    ml/                features, training, prediction
  tests/
frontend/
  src/
    api/               all calls to the backend
    hooks/             usePolling
    components/        HealthCard, AlertList, SensorChart
    pages/             Dashboard
```

## Design decisions

- **The model never sees hidden simulator variables.** Columns such as the true clog level and fault flags exist only to create training labels and to score the models. A real sensor could never report them.
- **Split by filter, not by row.** Neighbouring readings from one filter are nearly identical, so a random row split would leak test data into training and flatter the results.
- **Business rules are separate from ML.** Turning "41.7 hours left" into "Needs Maintenance" is a decision, kept in small tested functions.
- **Anomaly flags are not stored during warm-up.** The Isolation Forest was trained on post-warm-up data, and about 70% of healthy readings from a brand-new filter look anomalous to it (distribution shift).
- **Persistence before alerting.** Windows of readings, not single readings, trigger anomaly and dust alerts, to avoid alert fatigue.

## Honest limitations

- **Everything is simulated.** The models learn my assumptions about how filters clog, not real filters. Reported accuracy shows the pipeline works; it is **not** evidence of real-world performance. With real data the models would need retraining and the thresholds recalibrating.
- **Thresholds are assumptions** (a 1200 Pa replacement limit, PM2.5 alert levels of 5 and 15 µg/m³) and should come from filter datasheets and site rules.
- **Some faults are slow to detect** (up to about 36 simulated hours in testing), and the anomaly detector can falsely flag extreme end-of-life readings.
- **Alerts are computed from current data, not stored**, so there is no alert history.
- **The simulator's work-shift pattern follows reading count, not the clock**, so shift changes can appear at the wrong clock times on charts.
- **Features assume readings every 5 minutes**; irregular sampling is not handled yet.
- **No authentication** on the API, and tables are created with `create_all` instead of migrations.
- The dashboard hard-codes one extractor and the pressure limit.

## Roadmap

- Deployment: backend on Render, frontend on Vercel
- Alert history table, API keys for devices, database migrations (Alembic)
- Extractor selector, and thresholds served by the API
- Retraining and recalibrating on real sensor data