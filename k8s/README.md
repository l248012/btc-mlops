# Kubernetes Deployment

## Overview

The Bitcoin forecasting microservice is deployed on a
single-node Minikube Kubernetes cluster using the Docker driver.

The application serves an ARIMA(1,1,1) model through Flask
and Gunicorn. The deployment uses a published, Git SHA-tagged
Docker Hub image.

## Environment

- Docker Engine: 29.10.1
- Minikube: v1.39.0
- Kubernetes server: v1.37.0
- kubectl: v1.36.1
- Helm: v3.22.1
- Minikube memory allocation: 3072 MiB
- Metrics Server: enabled
- NGINX Ingress: enabled
- Storage provisioner: enabled

## Kubernetes Manifests

| Manifest | Purpose |
|---|---|
| configmap-secret.yaml | Configuration and reload authentication |
| pvc.yaml | Persistent model and historical data storage |
| deployment.yaml | Three initial Flask replicas |
| service.yaml | ClusterIP and NodePort services |
| hpa.yaml | CPU-based horizontal autoscaling |
| ingress.yaml | Hostname-based HTTP routing |

## Deployment Configuration

- Initial replicas: 3
- Container port: 5000
- CPU request: 100m
- CPU limit: 500m
- Memory request: 128Mi
- Memory limit: 512Mi
- Liveness endpoint: GET /health
- Readiness endpoint: GET /health
- Probe initial delay: 15 seconds
- Probe period: 10 seconds
- Gunicorn workers: 1 per pod
- Non-root UID and GID: 10001
- Deployment strategy: RollingUpdate

## Configuration and Secrets

The ConfigMap contains production configuration.

The Secret contains MODEL_RELOAD_TOKEN, which must match
the private token used by the existing Airflow environment.

The committed Secret manifest contains only a placeholder.

The actual Secret was applied separately using server-side
apply and the private token from the ignored .env file.

Do not apply the placeholder Secret over the live Secret.
Do not blindly run kubectl apply -f k8s/.

Kubernetes Secrets use base64 encoding, which is not
encryption. Real secret values must not be committed.

## Persistent Storage

Two static hostPath persistent volumes are configured:

| PVC | Capacity | Container mount |
|---|---|---|
| btc-model-pvc | 2Gi | /app/models |
| btc-data-pvc | 2Gi | /app/data |

Both volumes use ReadWriteOnce and Retain.

All application replicas mount both claims as read-only.

The original Minikube 9p mount approach failed because
the host environment did not support the required filesystem.

Docker cp also failed to access the destination directories.

These limitations were resolved using docker exec standard
input streaming, SHA256 verification and atomic file replacement.

Persistent node directories:

- /data/btc-mlops/models
- /data/btc-mlops/data

The transferred model and historical datasets were verified
against their original SHA256 checksums.

This design supports persistence across application pod
replacement. Persistence after deletion of the entire
Minikube cluster is not guaranteed.

The hostPath storage contains synchronized copies rather
than a live mount of the Airflow host directories.

Airflow-to-Kubernetes artifact synchronization must be
performed explicitly as part of the end-to-end workflow.

## Service Exposure

Internal service:

- Name: btc-forecast-service
- Type: ClusterIP
- Port: 80
- Target port: 5000

External service:

- Name: btc-forecast-nodeport
- Type: NodePort
- NodePort: 30500
- Target port: 5000

The recorded Minikube IP was 192.168.49.2.

Direct pod connectivity, internal DNS, ClusterIP routing,
NodePort routing and external API access were verified.

All 18 API integration tests passed against Kubernetes.

## Ingress

- Class: nginx
- Hostname: btc-forecast.local
- Path: /
- Path type: Prefix
- Backend: btc-forecast-service:80

For temporary local access, use:

    kubectl port-forward -n ingress-nginx \
      svc/ingress-nginx-controller 8081:80

In another terminal:

    curl --noproxy '*' \
      --resolve btc-forecast.local:8081:127.0.0.1 \
      http://btc-forecast.local:8081/health

Seven-day prediction:

    curl --noproxy '*' \
      --resolve btc-forecast.local:8081:127.0.0.1 \
      -X POST http://btc-forecast.local:8081/predict \
      -H 'Content-Type: application/json' \
      -d '{"forecast_days":7}'

The NGINX controller is used for the isolated academic
environment, not as a recommendation for new public
production infrastructure.

## Horizontal Pod Autoscaler

- Minimum replicas: 2
- Maximum replicas: 8
- CPU utilization target: 60 percent

Metrics Server supplies resource measurements to the HPA.

The HPA reduced the idle deployment to two replicas.
Under prediction load, Kubernetes automatically increased
the replica count from 2 to 3, then 6, and finally 8.

All eight replicas became Ready without container restarts.

## Load Testing

Test performed on December 1, 2026.

Locust generated concurrent POST /predict requests
through the NGINX Ingress controller.

Configuration:

- Locust version: 2.32.9
- Concurrent users: 30
- Spawn rate: 5 users per second
- Test duration: 180 seconds
- Prediction duration: 7 days

### Actual Results

| Metric | Result |
|---|---:|
| Total requests | 158464 |
| Successful requests | 158464 |
| Failed requests | 0 |
| Failure rate | 0.00% |
| Average throughput | 882.34 requests/sec |
| Average response time | 32.85 ms |
| Median response time | 16 ms |
| P95 response time | 110 ms |
| P99 response time | 150 ms |
| Baseline replicas | 2 |
| Peak ready replicas | 8 |
| Container restarts | 0 |

### Reproducing the Load Test

Create an isolated Python environment:

    python3.10 -m venv ~/.venvs/btc-loadtest

    ~/.venvs/btc-loadtest/bin/pip install \
      -r loadtest/requirements.txt

With the Ingress port-forward running:

    ~/.venvs/btc-loadtest/bin/locust \
      -f loadtest/locustfile.py \
      --headless \
      --host http://127.0.0.1:8081 \
      --users 30 \
      --spawn-rate 5 \
      --run-time 3m \
      --csv /tmp/btc-loadtest \
      --csv-full-history \
      --html /tmp/btc-loadtest.html

Monitor autoscaling from another terminal:

    kubectl get hpa btc-forecast-hpa --watch

## Performance Analysis

The deployment successfully handled 158464 prediction
requests without failed requests during the measured test.

The HPA increased the ready replica count fourfold,
from two to eight replicas.

Minikube memory utilization increased from 59.30 percent
before testing to 83.59 percent after testing.

All application replicas remained healthy, and the existing
Docker Compose Airflow and PostgreSQL services remained
operational.

The HPA reported a peak CPU utilization of 731 percent
relative to requested CPU. Some pod CPU measurements also
exceeded their configured 500m limits.

This measurement inconsistency requires further investigation.
The original metrics are retained without modification.

SuccessfulRescale events and eight Ready replicas independently
confirm that automatic scale-out occurred.

The results describe this specific local load test and do
not guarantee equivalent performance in other environments.

## Evidence

The following evidence was generated outside the Git repository:

- Kubernetes deployment and service verification logs
- ConfigMap, Secret and PVC verification logs
- HPA watch output and scaling events
- Locust HTML report
- Locust CSV statistics and history
- CPU utilization graph
- HPA replica scaling graph
- Request throughput graph
- Response time percentile graph

Evidence directory:

D:/Projects/btc-mlops-ss/D07_load_testing_20261201_192731

## Final End-to-End Verification

All required manual end-to-end checks succeeded
on December 1, 2026.

### Kubernetes Self-Healing

One running Flask pod was deliberately deleted.

Kubernetes automatically created a replacement
within an observed recovery duration of 23 seconds.

All 31 sampled health requests succeeded.

Both persistent volume claims retained their
original UIDs and bound volumes.

All four persistent artifact checksums
remained unchanged.

### Airflow Integration

Successful manual execution:

    manual_end_to_end_20261201_195146

All five tasks completed successfully in
32.13 seconds.

The ARIMA candidate achieved 2.1963 percent MAPE
and passed the 5 percent acceptance threshold.

Previous production model:

    20261201-120427-086014

Updated production model:

    20261201-145216-934451

### Model Synchronization

After successful model registration, execute:

    bash scripts/sync_k8s_model.sh

The script transfers the accepted model,
evaluation metrics and both historical datasets
into Kubernetes persistent storage.

All four artifact checksums are verified.

Authenticated reload requests are sent to
all Ready Flask replicas.

Both running replicas loaded the updated
production model without container restarts.

This is an explicitly invoked host-side
publication step, not an automatic Kubernetes
publication task inside every scheduled DAG run.

### Final API Verification

All 18 integration tests passed through
NGINX Ingress.

The updated API returned seven consecutive
predictions covering December 1 through
December 7, 2026.

Unauthorized model reload returned HTTP 401.

Invalid forecast duration returned HTTP 400.

The final deployment retained two Ready replicas.

Both persistent volume claims remained Bound.

The Horizontal Pod Autoscaler remained operational.

### CI/CD and Registry

The Part D GitHub Actions workflow succeeded.

The corresponding Docker Hub image manifest
was independently retrieved using
docker buildx imagetools inspect.

Application image updates and model updates
are managed independently.
