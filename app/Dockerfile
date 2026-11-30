# Stage 1: Build Python dependencies.
FROM python:3.10-slim AS builder

WORKDIR /build

ENV PIP_NO_CACHE_DIR=1

COPY requirements.txt .

RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --upgrade pip \
    && /opt/venv/bin/pip install -r requirements.txt


# Stage 2: Production runtime.
FROM python:3.10-slim AS runtime

WORKDIR /app

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    MODEL_DIR=/app/models \
    DATA_DIR=/app/data \
    MODEL_STAGE=production \
    LOG_LEVEL=INFO \
    PORT=5000 \
    GUNICORN_WORKERS=2 \
    GUNICORN_TIMEOUT=60 \
    OPENBLAS_NUM_THREADS=1 \
    OMP_NUM_THREADS=1 \
    MKL_NUM_THREADS=1

# Copy installed dependencies.
COPY --from=builder /opt/venv /opt/venv

# Create a non-root application user.
RUN groupadd --gid 10001 appgroup \
    && useradd --uid 10001 \
       --gid appgroup \
       --create-home appuser \
    && mkdir -p /app/models /app/data \
    && chown -R appuser:appgroup /app

# Copy application and training source code.
COPY --chown=appuser:appgroup app/ /app/app/
COPY --chown=appuser:appgroup src/ /app/src/

# Run as a non-root user.
USER appuser

EXPOSE 5000

HEALTHCHECK --interval=30s \
    --timeout=10s \
    --start-period=20s \
    --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.getenv('PORT', '5000') + '/health', timeout=5)"

CMD ["gunicorn", "--config", "app/gunicorn.conf.py", "app.app:app"]