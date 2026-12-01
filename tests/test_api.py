import numpy as np
import pytest

from app import app as api


class MockModel:
    """Mock forecasting model for isolated API testing."""

    def forecast(self, steps):
        return np.full(steps, 60000.0)


@pytest.fixture
def client(monkeypatch):
    """Create a Flask test client with a mock model."""

    artifact = {
        "model": MockModel(),
        "model_version": "test-v1",
        "last_date": "2026-01-01",
        "metrics": {
            "model_version": "test-v1",
            "model_type": "ARIMA",
            "arima_order": [1, 1, 1],
            "mae": 100.0,
            "rmse": 120.0,
            "mape": 0.5,
            "test_days": 7,
            "training_samples": 100,
            "last_data_date": "2026-01-01",
        },
    }

    monkeypatch.setattr(
        api,
        "load_model",
        lambda: artifact,
    )

    monkeypatch.setitem(
        api.app.config,
        "TESTING",
        True,
    )

    with api.app.test_client() as test_client:
        yield test_client


# Health endpoint tests.

def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200

    data = response.get_json()

    assert data["status"] == "ok"
    assert data["model_version"] == "test-v1"
    assert "model_stage" in data
    assert "uptime" in data
    assert data["uptime"] >= 0


# Successful prediction tests.

def test_predict_default(client):
    response = client.post(
        "/predict",
        json={},
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["symbol"] == "BTC-USD"
    assert data["currency"] == "USD"
    assert data["model_version"] == "test-v1"
    assert data["forecast_days"] == 7
    assert len(data["predictions"]) == 7

    assert (
        data["predictions"][0]["date"]
        == "2026-01-02"
    )

    assert (
        data["predictions"][-1]["date"]
        == "2026-01-08"
    )

    for prediction in data["predictions"]:
        assert prediction["predicted_close"] == 60000.0


@pytest.mark.parametrize("forecast_days", [1, 3, 7])
def test_predict_custom_days(client, forecast_days):
    response = client.post(
        "/predict",
        json={"forecast_days": forecast_days},
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["forecast_days"] == forecast_days
    assert len(data["predictions"]) == forecast_days


# Forecast duration validation tests.

@pytest.mark.parametrize(
    "invalid_days",
    [0, -1, 8, "seven", 2.5, None, True],
)
def test_invalid_forecast_days(client, invalid_days):
    response = client.post(
        "/predict",
        json={"forecast_days": invalid_days},
    )

    assert response.status_code == 400
    assert "error" in response.get_json()


# Invalid request payload tests.

def test_null_payload(client):
    response = client.post(
        "/predict",
        data="null",
        content_type="application/json",
    )

    assert response.status_code == 400
    assert "error" in response.get_json()


def test_malformed_json(client):
    response = client.post(
        "/predict",
        data='{"forecast_days":',
        content_type="application/json",
    )

    assert response.status_code == 400
    assert "error" in response.get_json()


def test_json_array_payload(client):
    response = client.post(
        "/predict",
        json=[1, 2, 3],
    )

    assert response.status_code == 400
    assert "error" in response.get_json()


def test_missing_content_type(client):
    response = client.post("/predict")

    assert response.status_code == 400
    assert "error" in response.get_json()


def test_unknown_parameter(client):
    response = client.post(
        "/predict",
        json={"unknown": 123},
    )

    assert response.status_code == 400
    assert "error" in response.get_json()


# Model metrics endpoint test.

def test_metrics(client):
    response = client.get("/metrics")

    assert response.status_code == 200

    data = response.get_json()

    assert data["model_version"] == "test-v1"
    assert data["model_type"] == "ARIMA"
    assert data["mae"] == 100.0
    assert data["rmse"] == 120.0
    assert data["mape"] == 0.5
    assert data["test_days"] == 7


# Internal server error tests.

def test_prediction_error(client, monkeypatch):
    def broken_model():
        raise RuntimeError("Simulated model failure")

    monkeypatch.setattr(
        api,
        "load_model",
        broken_model,
    )

    response = client.post(
        "/predict",
        json={},
    )

    assert response.status_code == 500
    assert response.get_json()["error"] == (
        "Internal server error."
    )


def test_metrics_error(client, monkeypatch):
    def broken_model():
        raise RuntimeError("Simulated metrics failure")

    monkeypatch.setattr(
        api,
        "load_model",
        broken_model,
    )

    response = client.get("/metrics")

    assert response.status_code == 500
    assert "error" in response.get_json()


def test_health_model_unavailable(client, monkeypatch):
    def unavailable_model():
        raise FileNotFoundError("Model file not found")

    monkeypatch.setattr(
        api,
        "load_model",
        unavailable_model,
    )

    response = client.get("/health")

    assert response.status_code == 503

    data = response.get_json()

    assert data["status"] == "error"
    assert data["message"] == "Model is unavailable."


# Invalid model output tests.

@pytest.mark.parametrize(
    "invalid_predictions",
    [
        np.full(7, np.nan),
        np.full(7, np.inf),
        np.full(7, -100.0),
        np.full(3, 60000.0),
    ],
    ids=[
        "nan-predictions",
        "infinite-predictions",
        "negative-prices",
        "incorrect-forecast-length",
    ],
)
def test_invalid_model_output(
    client,
    monkeypatch,
    invalid_predictions,
):
    class InvalidModel:

        def forecast(self, steps):
            return invalid_predictions

    artifact = {
        "model": InvalidModel(),
        "model_version": "test-v1",
        "last_date": "2026-01-01",
    }

    monkeypatch.setattr(
        api,
        "load_model",
        lambda: artifact,
    )

    response = client.post(
        "/predict",
        json={},
    )

    assert response.status_code == 500
    assert "error" in response.get_json()


def test_reload_requires_token(monkeypatch):
    monkeypatch.setattr(
        api,
        "MODEL_RELOAD_TOKEN",
        "test-secret",
    )

    with api.app.test_client() as client:
        response = client.post("/reload")

    assert response.status_code == 401


def test_reload_success(monkeypatch):
    monkeypatch.setattr(
        api,
        "MODEL_RELOAD_TOKEN",
        "test-secret",
    )

    monkeypatch.setattr(
        api,
        "load_model",
        lambda: {"model_version": "test-v2"},
    )

    with api.app.test_client() as client:
        response = client.post(
            "/reload",
            headers={"X-Reload-Token": "test-secret"},
        )

    assert response.status_code == 200
    assert response.get_json()["model_version"] == "test-v2"


def test_reload_failure(monkeypatch):
    monkeypatch.setattr(
        api,
        "MODEL_RELOAD_TOKEN",
        "test-secret",
    )

    def failing_load_model():
        raise RuntimeError("Test model loading failure")

    monkeypatch.setattr(
        api,
        "load_model",
        failing_load_model,
    )

    with api.app.test_client() as client:
        response = client.post(
            "/reload",
            headers={"X-Reload-Token": "test-secret"},
        )

    assert response.status_code == 500


def test_reload_not_configured(monkeypatch):
    monkeypatch.setattr(
        api,
        "MODEL_RELOAD_TOKEN",
        "",
    )

    with api.app.test_client() as client:
        response = client.post("/reload")

    assert response.status_code == 503
