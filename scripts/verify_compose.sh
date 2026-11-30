#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

echo "=================================================="
echo "Bitcoin MLOps - Docker Compose Verification"
echo "=================================================="

echo ""
echo "Execution date: $(date -Iseconds)"

echo ""
echo "[1/10] Checking Docker Compose configuration..."
docker compose config --quiet
echo "Compose configuration: OK"

echo ""
echo "[2/10] Checking container status..."
docker compose ps -a

for service in postgres flask-api airflow-webserver airflow-scheduler
do
    container_id="$(docker compose ps -q "$service")"

    if [[ -z "$container_id" ]]; then
        echo "ERROR: $service container is not running."
        exit 1
    fi

    status="$(docker inspect \
        --format='{{.State.Health.Status}}' \
        "$container_id")"

    echo "$service: $status"

    if [[ "$status" != "healthy" ]]; then
        echo "ERROR: $service is not healthy."
        exit 1
    fi
done

echo ""
echo "[3/10] Checking Airflow dependencies..."
docker compose exec -T airflow-scheduler python -m pip check

echo ""
echo "[4/10] Checking Airflow version and database..."
docker compose exec -T airflow-scheduler airflow version
docker compose exec -T airflow-scheduler airflow db check

echo ""
echo "[5/10] Checking Airflow health endpoint..."

python - <<'PY'
import json
from urllib.request import urlopen

with urlopen(
    "http://localhost:8080/health",
    timeout=10,
) as response:
    result = json.loads(response.read())

print(json.dumps(result, indent=4))

assert result["metadatabase"]["status"] == "healthy"
assert result["scheduler"]["status"] == "healthy"

print("Airflow health validation: PASSED")
PY

echo ""
echo "[6/10] Checking ML dependencies and pipeline imports..."

docker compose exec -T airflow-scheduler python - <<'PY'
import pandas
import numpy
import statsmodels
import sklearn
import yfinance

from src.etl_fetch import fetch_data
from src.preprocess import preprocess_data
from src.train_forecast import train_model

print("Pandas:", pandas.__version__)
print("NumPy:", numpy.__version__)
print("Statsmodels:", statsmodels.__version__)
print("Scikit-learn:", sklearn.__version__)
print("Yfinance:", yfinance.__version__)

print("ML dependencies: OK")
print("Pipeline imports: OK")
PY

echo ""
echo "[7/10] Checking shared storage..."

docker compose exec -T airflow-scheduler python - <<'PY'
import os
import tempfile
from pathlib import Path

data_dir = Path(os.environ["DATA_DIR"])
model_dir = Path(os.environ["MODEL_DIR"])

required_files = [
    data_dir / "raw" / "btc_usd.csv",
    data_dir / "processed" / "btc_processed.csv",
    model_dir / "model.pkl",
    model_dir / "metrics.json",
]

for path in required_files:
    print(f"{path}: {path.is_file()}")
    assert path.is_file(), f"Missing file: {path}"

for directory in [
    data_dir / "raw",
    data_dir / "processed",
    model_dir,
]:
    with tempfile.NamedTemporaryFile(
        mode="w",
        dir=directory,
        prefix="permission_test_",
    ) as file:
        file.write("Permission test")
        file.flush()

    print(f"{directory}: WRITABLE")

print("Shared storage validation: PASSED")
PY

echo ""
echo "[8/10] Checking internal network communication..."

docker compose exec -T airflow-scheduler python - <<'PY'
import json
from urllib.request import urlopen

url = "http://flask-api:5000/health"

with urlopen(url, timeout=10) as response:
    result = json.loads(response.read())

    assert response.status == 200
    assert result["status"] == "ok"

print(json.dumps(result, indent=4))
print("Internal network validation: PASSED")
PY

echo ""
echo "[9/10] Running Flask API integration tests..."

API_BASE_URL=http://localhost:5000 \
    python tests/integration_api.py

echo ""
echo "[10/10] Checking container resources..."

docker stats --no-stream
free -h

echo ""
echo "=================================================="
echo "ALL DOCKER COMPOSE VERIFICATION CHECKS PASSED"
echo "=================================================="