#!/usr/bin/env bash

set -euo pipefail
set +x

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$PROJECT_DIR"

test "$(kubectl config current-context)" = "minikube"

echo "=================================================="
echo "AIRFLOW TO KUBERNETES MODEL SYNCHRONIZATION"
echo "=================================================="
echo "Execution date: $(date -Iseconds)"

PYTHON="${PYTHON_BIN:-python}"

for file in \
    models/model.pkl \
    models/metrics.json \
    data/raw/btc_usd.csv \
    data/processed/btc_processed.csv
do
    test -s "$file"
done

for claim in btc-model-pvc btc-data-pvc
do
    test "$(kubectl get pvc "$claim" \
        -n default \
        -o jsonpath='{.status.phase}')" = "Bound"
done

echo ""
echo "[1/5] Validating registered production model"

EXPECTED_VERSION="$("$PYTHON" - <<'PY'
import json
import math
import pickle
import sys

from pathlib import Path

metrics = json.loads(
    Path("models/metrics.json").read_text()
)

settings = {}

for line in Path(".env").read_text().splitlines():
    if "=" in line and not line.startswith("#"):
        key, value = line.split("=", 1)
        settings[key.strip()] = value.strip()

threshold = float(
    settings.get("MODEL_MAX_MAPE", "5.0")
)

assert math.isfinite(threshold) and threshold > 0

for key in ("mae", "rmse", "mape"):
    value = float(metrics[key])

    assert math.isfinite(value)
    assert value >= 0

assert metrics["mape"] <= threshold
assert metrics["test_days"] == 7

# Load only our own locally generated trusted artifact.
with Path("models/model.pkl").open("rb") as file:
    artifact = pickle.load(file)

assert artifact["model_version"] == metrics["model_version"]
assert artifact["metrics"] == metrics

print(
    f"Registered model MAPE: {metrics['mape']}%",
    file=sys.stderr,
)

print(
    f"Acceptance threshold: {threshold}%",
    file=sys.stderr,
)

print(metrics["model_version"])
PY
)"

echo "Accepted source model: $EXPECTED_VERSION"

OLD_VERSION="$(docker exec minikube \
    cat /data/btc-mlops/models/metrics.json \
    | "$PYTHON" -c \
    'import sys,json; print(json.load(sys.stdin)["model_version"])')"

echo "Previous Kubernetes model: $OLD_VERSION"

if [[ "$EXPECTED_VERSION" < "$OLD_VERSION" ]]; then
    echo "ERROR: Refusing to publish an older model version."
    exit 1
fi

echo ""
echo "[2/5] Staging and verifying all artifacts"

STAGING_ID="$(date +%Y%m%d%H%M%S)-$$"

STAGING_DIR="/data/btc-mlops/.sync-$STAGING_ID"

cleanup() {
    docker exec --user root minikube \
        rm -rf -- "$STAGING_DIR" \
        >/dev/null 2>&1 || true
}

trap cleanup EXIT

docker exec --user root minikube mkdir -p \
    "$STAGING_DIR/models" \
    "$STAGING_DIR/data/raw" \
    "$STAGING_DIR/data/processed"

stage_file() {
    local source="$1"
    local destination="$STAGING_DIR/$source"

    docker exec -i --user root minikube \
        sh -c '
            set -eu
            cat > "$1"
            chmod 644 "$1"
            chown 10001:10001 "$1"
        ' sh "$destination" < "$source"

    local source_hash
    local staged_hash

    source_hash="$(sha256sum "$source" \
        | awk '{print $1}')"

    staged_hash="$(docker exec minikube \
        sha256sum "$destination" \
        | awk '{print $1}')"

    test "$source_hash" = "$staged_hash"

    echo "[PASS] Staged and verified: $source"
}

for file in \
    data/raw/btc_usd.csv \
    data/processed/btc_processed.csv \
    models/metrics.json \
    models/model.pkl
do
    stage_file "$file"
done

# Confirm source files did not change during staging.
for file in \
    data/raw/btc_usd.csv \
    data/processed/btc_processed.csv \
    models/metrics.json \
    models/model.pkl
do
    test "$(sha256sum "$file" | awk '{print $1}')" \
        = "$(docker exec minikube \
        sha256sum "$STAGING_DIR/$file" \
        | awk '{print $1}')"
done

echo "[PASS] All staged artifacts match source files."

echo ""
echo "[3/5] Publishing verified artifacts"

for file in \
    data/raw/btc_usd.csv \
    data/processed/btc_processed.csv \
    models/metrics.json \
    models/model.pkl
do
    docker exec --user root minikube \
        mv -f \
        "$STAGING_DIR/$file" \
        "/data/btc-mlops/$file"

    echo "[PASS] Published: $file"
done

for file in \
    data/raw/btc_usd.csv \
    data/processed/btc_processed.csv \
    models/metrics.json \
    models/model.pkl
do
    SOURCE_HASH="$(sha256sum "$file" \
        | awk '{print $1}')"

    NODE_HASH="$(docker exec minikube \
        sha256sum "/data/btc-mlops/$file" \
        | awk '{print $1}')"

    test "$SOURCE_HASH" = "$NODE_HASH"

    echo "[PASS] Published checksum: $file"
done

echo ""
echo "[4/5] Reloading all ready Kubernetes replicas"

"$PYTHON" - "$EXPECTED_VERSION" <<'PY'
import json
import subprocess
import sys

expected_version = sys.argv[1]

payload = json.loads(
    subprocess.check_output(
        [
            "kubectl", "get", "pods",
            "-n", "default",
            "-l", "app=btc-forecast",
            "-o", "json",
        ],
        text=True,
    )
)

pods = [
    item["metadata"]["name"]
    for item in payload["items"]
    if not item["metadata"].get("deletionTimestamp")
    and any(
        condition["type"] == "Ready"
        and condition["status"] == "True"
        for condition in item.get(
            "status", {}
        ).get("conditions", [])
    )
]

assert pods, "No Ready Flask pods found."

program = """
import json
import os
import sys

from urllib.request import (
    ProxyHandler,
    Request,
    build_opener,
)

expected = sys.argv[1]

token = os.environ["MODEL_RELOAD_TOKEN"]

assert token

opener = build_opener(ProxyHandler({}))

base_url = "http://127.0.0.1:5000"

request = Request(
    base_url + "/reload",
    data=b"",
    headers={"X-Reload-Token": token},
    method="POST",
)

with opener.open(request, timeout=30) as response:
    result = json.loads(response.read())
    assert response.status == 200

assert result["status"] == "success"
assert result["model_version"] == expected

print("Reload response:")
print(json.dumps(result, indent=4))

for endpoint in ("/health", "/metrics"):
    with opener.open(
        base_url + endpoint,
        timeout=30,
    ) as response:
        result = json.loads(response.read())
        assert response.status == 200

    assert result["model_version"] == expected

    if endpoint == "/health":
        assert result["status"] == "ok"

    print("[PASS]", endpoint, expected)
"""

for pod in pods:
    print(f"\nReloading pod: {pod}", flush=True)

    subprocess.run(
        [
            "kubectl", "exec", "-i",
            "-n", "default",
            pod,
            "--", "python", "-",
            expected_version,
        ],
        input=program,
        text=True,
        check=True,
    )

print(f"\nVerified model version across {len(pods)} ready pods.")
PY

echo ""
echo "[5/5] Verifying live Kubernetes service"

NODE_IP="$(minikube ip)"

docker exec minikube \
    curl --noproxy '*' \
    -fsS --retry 3 \
    --max-time 15 \
    "http://$NODE_IP:30500/health" \
    | "$PYTHON" -c '
import json
import sys

result = json.load(sys.stdin)

assert result["status"] == "ok"
assert result["model_version"] == sys.argv[1]

print(json.dumps(result, indent=4))
print("[PASS] Live NodePort serves synchronized model.")
' "$EXPECTED_VERSION"

echo ""
echo "=================================================="
echo "MODEL SYNCHRONIZATION SUCCESSFUL"
echo "=================================================="
echo "Previous version: $OLD_VERSION"
echo "Synchronized version: $EXPECTED_VERSION"

if [[ "$OLD_VERSION" = "$EXPECTED_VERSION" ]]; then
    echo "Model version change: NO (same-version synchronization)"
else
    echo "Model version change: YES"
fi

echo "Artifact integrity: VERIFIED"
echo "Authenticated replica reload: VERIFIED"
echo "Live Kubernetes service: VERIFIED"
echo "=================================================="
