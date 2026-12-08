# Backend image. Build from the repo root with:  docker build -t smart-dust-backend ./backend
FROM python:3.13-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

# 1) Install dependencies FIRST. Docker caches each step, so this slow layer is only rebuilt
#    when requirements.txt changes, not on every code edit.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 2) Copy the code, then TRAIN THE MODELS inside the image. The .joblib files are not in Git
#    (they are build artifacts tied to the exact scikit-learn version), so every image makes its own.
COPY app ./app
RUN python -m app.ml.train

# 3) Do not run as root.
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

EXPOSE 8000
# Hosts like Render tell us which port to use through $PORT; default to 8000 locally.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]