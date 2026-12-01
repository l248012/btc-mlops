import hashlib
import json
import os
import subprocess
import sys

from datetime import timedelta
from pathlib import Path
from urllib.request import Request, urlopen

import pendulum

from airflow import DAG
from airflow.operators.python import (
    PythonOperator,
    ShortCircuitOperator,
)


PROJECT_DIR = Path(
    os.getenv(
        "PYTHONPATH",
        "/opt/airflow/project",
    ).split(os.pathsep)[0]
)

MODEL_DIR = Path(
    os.getenv(
        "MODEL_DIR",
        "/opt/airflow/project/models",
    )
)

API_BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://flask-api:5000",
).rstrip("/")


def run_module(module_name, extra_env=None):
    """Execute an existing project module in a subprocess."""
    environment = os.environ.copy()

    if extra_env:
        environment.update(extra_env)

    subprocess.run(
        [sys.executable, "-m", module_name],
        cwd=PROJECT_DIR,
        env=environment,
        check=True,
    )


def fetch_task():
    """Download daily Bitcoin historical data."""
    print("Starting BTC-USD data ingestion.")

    run_module("src.etl_fetch")

    print("Data ingestion completed.")


def preprocess_task():
    """Clean historical data and generate technical indicators."""
    print("Starting data preprocessing.")

    run_module("src.preprocess")

    print("Preprocessing completed.")


def train_task(**context):
    """Train a candidate model without overwriting production."""
    run_identifier = hashlib.sha256(
        context["run_id"].encode()
    ).hexdigest()[:16]

    candidate_dir = (
        MODEL_DIR / "candidates" / run_identifier
    )

    candidate_dir.mkdir(parents=True, exist_ok=True)

    print(f"Candidate directory: {candidate_dir}")

    run_module(
        "src.train_forecast",
        extra_env={
            "MODEL_DIR": str(candidate_dir),
        },
    )

    metrics_path = candidate_dir / "metrics.json"
    model_path = candidate_dir / "model.pkl"

    if not metrics_path.is_file():
        raise FileNotFoundError("Candidate metrics missing.")

    if not model_path.is_file():
        raise FileNotFoundError("Candidate model missing.")

    with metrics_path.open() as file:
        metrics = json.load(file)

    print("Candidate evaluation metrics:")
    print(json.dumps(metrics, indent=4))

    return str(candidate_dir)


def register_task(**context):
    """Register the candidate only if evaluation passes."""
    from src.model_registry import register_model

    candidate_path = context["ti"].xcom_pull(
        task_ids="train_candidate"
    )

    if not candidate_path:
        raise RuntimeError("Candidate path was not returned.")

    max_mape = float(
        os.getenv("MODEL_MAX_MAPE", "5.0")
    )

    accepted = register_model(
        candidate_dir=candidate_path,
        production_dir=MODEL_DIR,
        max_mape=max_mape,
    )

    return accepted


def reload_task():
    """Notify Flask and verify that the new model was loaded."""
    token = os.environ["MODEL_RELOAD_TOKEN"]

    metrics_path = MODEL_DIR / "metrics.json"

    with metrics_path.open() as file:
        metrics = json.load(file)

    expected_version = metrics["model_version"]

    request = Request(
        f"{API_BASE_URL}/reload",
        method="POST",
        headers={
            "X-Reload-Token": token,
        },
        data=b"",
    )

    with urlopen(request, timeout=30) as response:
        result = json.loads(response.read())

    print("Flask reload response:")
    print(json.dumps(result, indent=4))

    if result.get("status") != "success":
        raise RuntimeError("Model reload was unsuccessful.")

    if result.get("model_version") != expected_version:
        raise RuntimeError("Reloaded model version mismatch.")

    print(f"Expected model version: {expected_version}")
    print("API MODEL RELOAD VERIFIED")


default_args = {
    "owner": "btc-mlops",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
}


with DAG(
    dag_id="btc_etl_pipeline",
    description="Daily Bitcoin ETL and model retraining pipeline",
    default_args=default_args,
    start_date=pendulum.datetime(2026, 11, 30, tz="UTC"),
    schedule="@daily",
    catchup=False,
    max_active_runs=1,
    dagrun_timeout=timedelta(minutes=30),
    tags=["bitcoin", "mlops", "etl", "forecasting"],
) as dag:

    fetch_data = PythonOperator(
        task_id="fetch_data",
        python_callable=fetch_task,
        execution_timeout=timedelta(minutes=5),
    )

    preprocess_data = PythonOperator(
        task_id="preprocess_data",
        python_callable=preprocess_task,
        execution_timeout=timedelta(minutes=5),
    )

    train_candidate = PythonOperator(
        task_id="train_candidate",
        python_callable=train_task,
        execution_timeout=timedelta(minutes=15),
    )

    register_candidate = ShortCircuitOperator(
        task_id="register_candidate",
        python_callable=register_task,
    )

    reload_api = PythonOperator(
        task_id="reload_api",
        python_callable=reload_task,
    )

    (
        fetch_data
        >> preprocess_data
        >> train_candidate
        >> register_candidate
        >> reload_api
    )
