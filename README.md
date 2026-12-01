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


## Part C — Airflow ETL and Kubeflow Orchestration

### Automated Airflow ETL Pipeline

DAG file:

`dags/btc_etl_pipeline.py`

The Bitcoin ETL pipeline executes daily using
Apache Airflow 2.10.5 with LocalExecutor.

Pipeline tasks:

1. Fetch historical BTC-USD data.
2. Clean data and calculate technical indicators.
3. Train an isolated ARIMA candidate model.
4. Conditionally register the accepted model.
5. Notify Flask through an authenticated HTTP request.

Candidate models are evaluated using the latest
seven historical observations.

The configurable maximum permitted MAPE is 5%.

Candidates that fail acceptance criteria do not
replace the existing production model.

### Model Reload

The Flask service exposes an authenticated endpoint:

POST /reload

Authentication uses MODEL_RELOAD_TOKEN.

The token is stored in the local environment and
must not be committed to Git.

### Verified Airflow Execution

Manual DAG run:

manual_verification_20261201_170336

All five tasks completed successfully.

Total DAG execution time: approximately 37.24 seconds.

Previous production model:

20261130-033612-720328

Verified updated production model:

20261201-120427-086014

Evaluation metrics from the verified manual run:

| Metric | Value |
|---|---:|
| MAE | 1312.9860 |
| RMSE | 1370.3812 |
| MAPE | 2.1963% |
| Training samples | 1394 |
| Test days | 7 |

Last historical observation: November 30, 2026.

The candidate passed the predefined MAPE threshold
and was successfully registered.

The evaluation errors increased relative to the
previous model, but the evaluation periods differ.

### Verified Seven-Day Forecast

| Date | Predicted close (USD) |
|---|---:|
| 2026-12-01 | 59560.30 |
| 2026-12-02 | 59552.45 |
| 2026-12-03 | 59554.95 |
| 2026-12-04 | 59554.15 |
| 2026-12-05 | 59554.41 |
| 2026-12-06 | 59554.33 |
| 2026-12-07 | 59554.35 |

These values are model predictions rather than
observed future Bitcoin closing prices.

### Kubeflow Pipelines Integration

Pipeline source:

`kubeflow/btc_kfp_pipeline.py`

Compiled specification:

`kubeflow/btc_kfp_pipeline.yaml`

The pipeline contains three independent container
components:

1. Historical Bitcoin data ingestion.
2. Data preprocessing and feature engineering.
3. ARIMA model training and evaluation.

Dataset and model artifacts are passed between
components using Kubeflow artifact interfaces.

The components reuse the existing Docker image
and Python training modules.

Install the Kubeflow SDK in a dedicated virtual
environment:

    python3.10 -m venv ~/.venvs/btc-kfp

    ~/.venvs/btc-kfp/bin/python -m pip install \
      -r kubeflow/requirements.txt

Compile the pipeline:

    ~/.venvs/btc-kfp/bin/python \
      kubeflow/btc_kfp_pipeline.py

A specific published image can be selected using
the BTC_PIPELINE_IMAGE environment variable.

The pipeline has been authored and compiled.
A full Kubeflow cluster deployment is outside
the scope of this implementation.

### Part C Testing Results

- Flake8 linting: Passed
- Python dependency validation: Passed
- Unit tests: 40/40 passed
- API integration tests: 18/18 passed
- Airflow DAG tasks: 5/5 succeeded

<!-- FINAL_ASSIGNMENT_RESULTS -->

# Final Assignment Implementation Results

Verification date: December 1, 2026.

## Project Overview

Production MLOps pipeline for seven-day Bitcoin closing
price forecasting using historical BTC-USD daily OHLCV data.

Technology stack:

- Flask and Gunicorn
- ARIMA time-series forecasting
- Docker and Docker Compose
- Apache Airflow and PostgreSQL
- Kubeflow Pipelines SDK
- Kubernetes and Minikube
- NGINX Ingress
- Horizontal Pod Autoscaler
- GitHub Actions and Docker Hub
- Locust load testing

## Submission Repositories

- GitHub: https://github.com/l248012/btc-mlops
- Docker Hub: https://hub.docker.com/r/talharao826/btc-forecast

## Assignment Implementation Summary

| Part | Implementation |
|---|---|
| A | Flask REST API, ARIMA forecasting and automated testing |
| B | Multi-stage Docker image, Docker Compose and CI/CD |
| C | Daily Airflow ETL and compiled Kubeflow pipeline |
| D | Kubernetes deployment, storage, networking and autoscaling |
| E | Self-healing, model updates and end-to-end verification |

## System Architecture

    Historical BTC-USD OHLCV Data
                |
                v
    Apache Airflow Daily ETL
                |
                v
    Data Preprocessing and Feature Engineering
                |
                v
    ARIMA Training and Seven-Day Evaluation
                |
                v
    Model Acceptance Gate: MAPE <= 5%
                |
                v
    Production Model Registry
          |                 |
          v                 v
    Compose API       Synchronization Script
                            |
                            v
                  Kubernetes Persistent Storage
                            |
                            v
                  Flask and Gunicorn Replicas
                            |
                            v
                  ClusterIP / NodePort Services
                            |
                            v
                       NGINX Ingress
                            |
                            v
                          Client

Additional orchestration and infrastructure:

    GitHub -> GitHub Actions -> Docker Hub -> Kubernetes

    Metrics Server -> HPA -> Flask Replicas

    Kubeflow SDK -> Compiled ML Pipeline YAML

The Kubeflow pipeline was compiled successfully.
Execution on a full Kubeflow cluster was not performed.

## Final Production Model

| Metric | Result |
|---|---:|
| Algorithm | ARIMA(1,1,1) |
| Model version | 20261201-145216-934451 |
| MAE | 1312.986 |
| RMSE | 1370.3812 |
| MAPE | 2.1963% |
| Acceptance threshold | 5.0% |
| Training observations | 1394 |
| Validation observations | 7 |
| Last historical date | 2026-11-30 |

The evaluation metrics describe a seven-day historical
holdout window, not guaranteed future forecasting accuracy.

## REST API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health | Application health and loaded model version |
| POST | /predict | One to seven daily price predictions |
| GET | /metrics | Model evaluation metrics |
| POST | /reload | Authenticated model reload |

The default prediction duration is seven days.

Invalid input returns HTTP 400.

Unauthorized reload requests return HTTP 401.

Internal prediction errors are handled gracefully.

## Final Seven-Day Forecast

| Date | Predicted closing price (USD) |
|---|---:|
| 2026-12-01 | 59560.30 |
| 2026-12-02 | 59552.45 |
| 2026-12-03 | 59554.95 |
| 2026-12-04 | 59554.15 |
| 2026-12-05 | 59554.41 |
| 2026-12-06 | 59554.33 |
| 2026-12-07 | 59554.35 |

These are model-generated predictions, not verified
future Bitcoin market prices.

## Automated Testing

- Python dependency validation: passed.
- Flake8 linting: passed.
- Pytest: 40 of 40 tests passed.
- Live API integration: 18 of 18 tests passed.
- Unauthorized model reload: HTTP 401.
- Invalid prediction duration: HTTP 400.

## Airflow End-to-End Verification

DAG ID:

    btc_etl_pipeline

Successful manual execution:

    manual_end_to_end_20261201_195146

All five tasks completed successfully:

1. fetch_data
2. preprocess_data
3. train_candidate
4. register_candidate
5. reload_api

Recorded DAG execution duration: 32.13 seconds.

Previous production model:

    20261201-120427-086014

New production model:

    20261201-145216-934451

The newly trained candidate passed the 5 percent
MAPE acceptance gate.

The new model artifact had a different SHA256 checksum.

The Docker Compose Flask API loaded the updated
production model.

The host-side synchronization script transferred
the accepted model artifacts into Kubernetes storage
and sent authenticated HTTP reload requests to
each Ready Flask replica.

Both running Kubernetes replicas successfully
loaded the new model without container restarts.

The unchanged historical dataset and deterministic
ARIMA configuration produced identical numerical
predictions after successful retraining.

## Kubernetes Configuration

- Three initial Flask replicas.
- CPU request: 100m per replica.
- CPU limit: 500m per replica.
- Memory request: 128Mi per replica.
- Memory limit: 512Mi per replica.
- HTTP liveness and readiness probes.
- ConfigMap and Secret environment variables.
- Two static persistent volumes with Retain policies.
- Model storage mounted at /app/models.
- Historical storage mounted separately at /app/data.
- ClusterIP service on port 80.
- NodePort service on port 30500.
- NGINX hostname: btc-forecast.local.
- HPA minimum replicas: 2.
- HPA maximum replicas: 8.
- HPA CPU target: 60 percent.

See k8s/README.md for additional infrastructure details.

## Load Testing Results

Locust generated continuous seven-day predictions
through NGINX Ingress using 30 concurrent users
for 180 seconds.

| Metric | Actual result |
|---|---:|
| Total requests | 158464 |
| Successful requests | 158464 |
| Failed requests | 0 |
| Failure rate | 0.00% |
| Average throughput | 882.34 requests/sec |
| Average latency | 32.85 ms |
| Median latency | 16 ms |
| P95 latency | 110 ms |
| P99 latency | 150 ms |
| Idle replicas | 2 |
| Peak Ready replicas | 8 |

Kubernetes HPA events confirmed automatic scaling:

    2 -> 3 -> 6 -> 8

After the load test, the deployment automatically
scaled back to two replicas.

Minikube memory utilization increased from
59.30 percent before testing to 83.59 percent
after testing.

## Self-Healing Results

One running Flask pod was deliberately deleted.

Deleted pod:

    btc-forecast-76dc9968cd-f56vz

Automatically created replacement pod:

    btc-forecast-76dc9968cd-2k78x

| Metric | Actual result |
|---|---:|
| Observed recovery duration | 23 seconds |
| Sampled health checks | 31 |
| Successful health checks | 31 |
| Failed health checks | 0 |
| Sampled availability | 100% |
| Preserved artifact checksums | 4 of 4 |
| Preserved persistent volume claims | 2 of 2 |

The replacement pod loaded the existing model
and successfully returned seven-day predictions.

Sampled availability does not guarantee the
absence of all downtime between observations.

## Synchronizing an Accepted Model

After a successful Airflow run, with no competing
training or artifact publication process:

    source ~/.venvs/btc-mlops/bin/activate

    bash scripts/sync_k8s_model.sh

The synchronization script validates the model,
enforces the acceptance threshold, verifies
SHA256 checksums, publishes artifacts and sends
authenticated reload requests to Ready replicas.

The script requires the existing Minikube cluster,
Docker access, bound PVCs and local production artifacts.

## Local Ingress API Access

Start temporary forwarding:

    kubectl port-forward -n ingress-nginx svc/ingress-nginx-controller 8081:80

In another terminal, query the health endpoint:

    curl --noproxy '*' --resolve btc-forecast.local:8081:127.0.0.1 http://btc-forecast.local:8081/health

Query seven-day predictions:

    curl --noproxy '*' --resolve btc-forecast.local:8081:127.0.0.1 -X POST http://btc-forecast.local:8081/predict -H 'Content-Type: application/json' -d '{"forecast_days":7}'

## CI/CD

GitHub Actions performs linting and unit testing
on main-branch pushes and pull requests.

Successful main-branch builds publish Docker
images tagged with the Git commit SHA and latest.

Previously verified infrastructure workflow:

https://github.com/l248012/btc-mlops/actions/runs/46669234086

The running Kubernetes deployment uses the
previously verified SHA-tagged Part C application image.

Application image updates and trained model updates
are managed independently.

## Engineering Limitations

- The original WSL 9p storage mount was unsupported.
- Docker cp failed for the Minikube storage paths.
- Artifact streaming through docker exec resolved
  the storage transfer limitations.
- Static hostPath volumes are suitable for this
  local single-node academic cluster.
- Persistence across pod replacement was verified.
- Persistence after complete cluster deletion
  is not guaranteed.
- Historical data uses a separate PVC at /app/data,
  while model storage is mounted at /app/models.
- Airflow automatically retrains and reloads
  the Compose Flask API.
- Kubernetes artifact publication requires explicit
  execution of the host-side synchronization script.
- Individual files are replaced atomically, rather
  than publishing the complete artifact set as
  a single atomic transaction.
- An earlier scheduled Airflow run failed during
  ingestion after one retry.
- The underlying ingestion error was not established.
- The latest manual Airflow execution succeeded.
- HPA reported a peak CPU utilization of 731 percent.
- Some CPU measurements exceeded the configured
  500m limits, despite independent quota verification.
- The original monitoring measurements remain unchanged.
- Two readiness probe timeout warnings occurred
  during the earlier scale-down operation.
- Locust results describe the measured local workload.
- NGINX Ingress is retained for the isolated assignment
  environment, not recommended for new public production.

## Security

Actual environment credentials and model reload
tokens are excluded from Git.

The committed Kubernetes Secret manifest contains
a placeholder rather than the real authentication token.

Do not overwrite the configured live Secret
with the placeholder.

Do not blindly execute kubectl apply -f k8s/.

## Evidence

Terminal logs, Airflow execution records,
Kubernetes events, Locust CSV statistics,
HTML reports and performance graphs were
collected separately under:

    D:/Projects/btc-mlops-ss

These records support the final technical report.
