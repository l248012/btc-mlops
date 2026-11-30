# Bitcoin Forecasting MLOps Pipeline

Assignment 3 - Production MLOps Pipeline:
Microservices, ETL, Orchestration and Kubernetes Deployment.

## 1. Project Overview

This project implements an end-to-end MLOps pipeline
for forecasting Bitcoin (BTC-USD) daily closing prices
for the next seven consecutive days.

The system includes historical data ingestion,
feature engineering, ARIMA model training, evaluation,
and a Flask REST API served using Gunicorn.

Subsequent stages include Docker containerization,
GitHub Actions CI/CD, Apache Airflow orchestration,
Kubeflow Pipelines, and Kubernetes deployment.

## 2. Team Members

| Student Name | Roll Number |
|---|---|
| Muhammad Talha | Your Roll Number |
| Student 2 | Roll Number |

## 3. Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3.10 |
| Dataset | BTC-USD |
| Data Source | Yahoo Finance |
| Data Processing | Pandas and NumPy |
| Forecasting Model | ARIMA |
| Model Training | Statsmodels |
| Model Evaluation | Scikit-learn |
| REST API | Flask |
| Production Server | Gunicorn |
| Unit Testing | Pytest |
| Integration Testing | Python urllib |
| Code Linting | Flake8 |
| Containerization | Docker (planned) |
| CI/CD | GitHub Actions (planned) |
| ETL Orchestration | Apache Airflow (planned) |
| ML Pipeline | Kubeflow Pipelines (planned) |
| Deployment | Kubernetes / Minikube (planned) |

## 4. Project Structure

```text
btc-mlops/
├── app/
│   ├── __init__.py
│   ├── app.py
│   └── gunicorn.conf.py
├── src/
│   ├── __init__.py
│   ├── etl_fetch.py
│   ├── preprocess.py
│   └── train_forecast.py
├── data/
│   ├── raw/
│   └── processed/
├── models/
├── tests/
│   ├── integration_api.py
│   └── test_api.py
├── scripts/
│   ├── train_pipeline.sh
│   └── check_quality.sh
├── screenshots/
├── check_python.py
├── requirements.txt
├── pytest.ini
├── .flake8
├── .gitignore
└── README.md
```

## 5. Local Environment Setup

Python 3.10 is recommended.

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Verify the Python environment:

```bash
python check_python.py
python -m pip check
```

## 6. Data Ingestion and Model Training

Execute the complete training pipeline:

```bash
bash scripts/train_pipeline.sh
```

Alternatively, execute individual stages:

```bash
python -m src.etl_fetch
python -m src.preprocess
python -m src.train_forecast
```

### 6.1. Data Ingestion

Historical Bitcoin daily OHLCV data is downloaded
from Yahoo Finance starting from January 1, 2023.

The dataset contains:

- Date
- Open
- High
- Low
- Close
- Volume

### 6.2. Data Preprocessing

The preprocessing stage performs:

- Chronological sorting.
- Missing value handling.
- Duplicate removal.
- Daily time-series validation.
- Seven-day moving average.
- Thirty-day moving average.
- Seven-day rolling volatility.

### 6.3. Forecasting Model

The project uses an ARIMA(1,1,1) model.

The latest seven historical observations are reserved
for model evaluation. The model is subsequently
retrained using the complete processed dataset.

The model uses historical closing prices as its
forecasting target.

### 6.4. Generated Artifacts

- data/raw/btc_usd.csv
- data/processed/btc_processed.csv
- models/model.pkl
- models/metrics.json

Generated datasets and model artifacts are excluded
from Git and can be recreated using the training pipeline.

Only trusted model artifacts should be deserialized.

## 7. Initial Model Evaluation

The initial evaluation was performed using the
seven-day test window from November 22 to November 28, 2026.

| Metric | Value |
|---|---:|
| MAE | 613.0088 USD |
| RMSE | 722.0655 USD |
| MAPE | 1.0118% |

Dataset statistics:

| Parameter | Value |
|---|---:|
| Raw records | 1428 |
| Processed records | 1399 |
| Training records | 1392 |
| Testing records | 7 |
| Final model observations | 1399 |

The final ARIMA model successfully converged.

These results represent the initial evaluation run.
They may change when the model is retrained.

## 8. Running the API

### 8.1. Development Server

```bash
python -m app.app
```

### 8.2. Production Server

The production API uses Gunicorn.

```bash
gunicorn --config app/gunicorn.conf.py app.app:app
```

Run with production environment settings:

```bash
MODEL_STAGE=production \
PORT=5000 \
GUNICORN_WORKERS=2 \
LOG_LEVEL=INFO \
gunicorn --config app/gunicorn.conf.py app.app:app
```

## 9. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /health | Status, uptime and model version |
| POST | /predict | Bitcoin closing price forecast |
| GET | /metrics | Model evaluation metrics |

### 9.1. Health Check

```bash
curl http://localhost:5000/health
```

### 9.2. Default Seven-Day Forecast

```bash
curl -X POST http://localhost:5000/predict \
  -H "Content-Type: application/json" \
  -d '{}'
```

### 9.3. Custom Forecast

```bash
curl -X POST http://localhost:5000/predict \
  -H "Content-Type: application/json" \
  -d '{"forecast_days": 3}'
```

The forecast_days parameter accepts integer values
between 1 and 7.

Forecast dates begin after the latest historical
observation available in the trained model.

### 9.4. Model Metrics

```bash
curl http://localhost:5000/metrics
```

### 9.5. HTTP Status Codes

| Status | Description |
|---|---|
| 200 | Successful request |
| 400 | Invalid request or parameters |
| 500 | Internal server error |
| 503 | Model unavailable during health check |

## 10. Environment Variables

| Variable | Default Value |
|---|---|
| DATA_DIR | data |
| MODEL_DIR | models |
| MODEL_STAGE | development |
| PORT | 5000 |
| LOG_LEVEL | INFO |
| GUNICORN_WORKERS | 2 |
| GUNICORN_TIMEOUT | 60 |
| API_BASE_URL | http://localhost:5000 |

## 11. Testing and Code Quality

### 11.1. Complete Quality Checks

```bash
bash scripts/check_quality.sh
```

This script verifies Python dependencies,
runs Flake8 linting, and executes all unit tests.

### 11.2. Unit Testing

```bash
python -m pytest
```

The unit testing suite contains 25 test cases covering:

- Successful endpoint responses.
- Default and custom forecast durations.
- Invalid forecast parameters.
- Invalid JSON payloads.
- Unsupported request parameters.
- Model evaluation metrics.
- Internal server errors.
- Model availability errors.
- Invalid model predictions.

Unit tests use mock models and do not require a
running API server or trained model artifacts.

### 11.3. Integration Testing

Start the API server before running integration tests:

```bash
python tests/integration_api.py
```

To test another deployment endpoint:

```bash
API_BASE_URL=http://localhost:5000 \
python tests/integration_api.py
```

The integration testing suite contains 18 test cases
covering successful and invalid HTTP requests.

### 11.4. Code Linting

```bash
python -m flake8 .
```

Flake8 settings are defined in the .flake8 file.

## Part B — Containerization and CI/CD

### Docker Architecture

The Flask forecasting microservice is containerized
using a multi-stage Dockerfile based on Python 3.10
slim.

The runtime container executes as a non-root user
with UID 10001 and uses Gunicorn as its production
WSGI server.

Model artifacts are mounted externally to support
independent model updates.

### Docker Compose Environment

The local environment includes:

- Flask forecasting API
- Apache Airflow 2.10.5
- Airflow scheduler using LocalExecutor
- Airflow webserver
- PostgreSQL 16
- Persistent metadata and log volumes
- Shared historical data and model storage

Start the environment:

    docker compose up -d

Verify the environment:

    bash scripts/verify_compose.sh

Access services:

- Flask API: http://localhost:5000
- Airflow Dashboard: http://localhost:8080

### Automated CI/CD

GitHub Actions workflow:

.github/workflows/ci_cd.yml

The workflow automatically performs:

1. Python dependency installation
2. Dependency compatibility checks
3. Flake8 linting
4. Pytest unit testing
5. Docker image building
6. Docker Hub authentication
7. Automated Docker image publishing

Images are published from successful main branch
builds using latest and full Git commit SHA tags.

Pull request workflows validate and build the image
without publishing it.

### Repository Links

GitHub:

https://github.com/l248012/btc-mlops

Docker Hub:

https://hub.docker.com/r/talharao826/btc-forecast

### Verified CI/CD Results

GitHub Actions run: 46495195495

- Linting and unit testing: Successful
- Docker build and publish: Successful
- Quality check duration: 34 seconds
- Docker build and publishing duration: 99 seconds
- Docker Compose verification: 10/10 checks passed
- Compose API integration tests: 18/18 passed