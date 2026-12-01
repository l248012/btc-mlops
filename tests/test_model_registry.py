import json

import pytest

from src.model_registry import meets_threshold, register_model


@pytest.fixture
def valid_metrics():
    return {
        "model_version": "candidate-v1",
        "mae": 600.0,
        "rmse": 720.0,
        "mape": 1.2,
        "test_days": 7,
    }


def test_acceptable_model(valid_metrics):
    assert meets_threshold(valid_metrics)


def test_threshold_boundary(valid_metrics):
    valid_metrics["mape"] = 5.0

    assert meets_threshold(valid_metrics)


def test_rejected_model(valid_metrics):
    valid_metrics["mape"] = 8.0

    assert not meets_threshold(valid_metrics)


@pytest.mark.parametrize(
    "invalid_value",
    [
        float("nan"),
        float("inf"),
        -1.0,
    ],
)
def test_invalid_metrics(valid_metrics, invalid_value):
    valid_metrics["mape"] = invalid_value

    assert not meets_threshold(valid_metrics)


def test_missing_metric(valid_metrics):
    del valid_metrics["mape"]

    assert not meets_threshold(valid_metrics)


def test_invalid_evaluation_window(valid_metrics):
    valid_metrics["test_days"] = 5

    assert not meets_threshold(valid_metrics)


def test_successful_registration(tmp_path, valid_metrics):
    candidate = tmp_path / "candidate"
    production = tmp_path / "production"

    candidate.mkdir()
    production.mkdir()

    (candidate / "model.pkl").write_bytes(b"new-model")
    (production / "model.pkl").write_bytes(b"old-model")

    (candidate / "metrics.json").write_text(
        json.dumps(valid_metrics)
    )

    assert register_model(candidate, production)

    assert (
        production / "model.pkl"
    ).read_bytes() == b"new-model"

    metrics = json.loads(
        (production / "metrics.json").read_text()
    )

    assert metrics["model_version"] == "candidate-v1"


def test_rejection_preserves_production(tmp_path, valid_metrics):
    candidate = tmp_path / "candidate"
    production = tmp_path / "production"

    candidate.mkdir()
    production.mkdir()

    valid_metrics["mape"] = 10.0

    (candidate / "model.pkl").write_bytes(b"rejected-model")

    (candidate / "metrics.json").write_text(
        json.dumps(valid_metrics)
    )

    (production / "model.pkl").write_bytes(b"old-model")
    (production / "metrics.json").write_text('{"version": "old"}')

    assert not register_model(candidate, production)

    assert (
        production / "model.pkl"
    ).read_bytes() == b"old-model"

    assert (
        production / "metrics.json"
    ).read_text() == '{"version": "old"}'


def test_missing_candidate_artifact(tmp_path):
    with pytest.raises(FileNotFoundError):
        register_model(
            tmp_path / "candidate",
            tmp_path / "production",
        )
