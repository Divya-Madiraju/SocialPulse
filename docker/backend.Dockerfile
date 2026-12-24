FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml backend/requirements.txt ./
RUN pip install --upgrade pip && \
    pip install -r requirements.txt "psycopg[binary]>=3.2.0" "redis>=5.1.0" "email-validator>=2.2.0"

COPY backend ./backend
COPY data_engine ./data_engine
COPY nlp_engine ./nlp_engine
COPY intelligence ./intelligence
COPY analytics ./analytics
COPY reporting ./reporting
COPY automation ./automation
COPY datasets ./datasets
COPY scripts ./scripts

RUN mkdir -p backend/storage/uploads backend/storage/reports ml_models/artifacts && \
    adduser --disabled-password --gecos "" appuser && \
    chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8000/api/v1/health || exit 1

CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
