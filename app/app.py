import logging
import os
import pickle
import time
from pathlib import Path

import numpy as np
import pandas as pd
from flask import Flask, jsonify, request
import hmac


# Application configuration.
MODEL_DIR = Path(os.getenv("MODEL_DIR", "models"))
MODEL_PATH = MODEL_DIR / "model.pkl"

MODEL_STAGE = os.getenv("MODEL_STAGE", "development")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

MODEL_RELOAD_TOKEN = os.getenv("MODEL_RELOAD_TOKEN", "")

logging.basicConfig(level=LOG_LEVEL)

app = Flask(__name__)

START_TIME = time.monotonic()

model_artifact = None
model_signature = None


def load_model():
    global model_artifact
    global model_signature

    # Detect changes to the saved model.
    file_stat = MODEL_PATH.stat()

    signature = (
        file_stat.st_ino,
        file_stat.st_mtime_ns,
        file_stat.st_size,
    )

    # Load the model if it is new or has been updated.
    if (
        model_artifact is None
        or signature != model_signature
    ):
        with open(MODEL_PATH, "rb") as file:
            artifact = pickle.load(file)

        model_artifact = artifact
        model_signature = signature

        app.logger.info(
            "Loaded model version: %s",
            artifact["model_version"],
        )

    return model_artifact


@app.route("/health", methods=["GET"])
def health():
    try:
        artifact = load_model()

        return jsonify({
            "status": "ok",
            "uptime": round(
                time.monotonic() - START_TIME,
                2,
            ),
            "model_version": artifact["model_version"],
            "model_stage": MODEL_STAGE,
        }), 200

    except Exception:
        app.logger.exception("Health check failed.")

        return jsonify({
            "status": "error",
            "message": "Model is unavailable.",
        }), 503


@app.route("/predict", methods=["POST"])
def predict():
    try:
        # Validate the request content type.
        if not request.is_json:
            return jsonify({
                "error": (
                    "Content-Type must be application/json."
                )
            }), 400

        payload = request.get_json(silent=True)

        # Validate the JSON payload.
        if not isinstance(payload, dict):
            return jsonify({
                "error": (
                    "Request body must be a JSON object."
                )
            }), 400

        # Reject unsupported request fields.
        unknown_fields = set(payload) - {"forecast_days"}

        if unknown_fields:
            return jsonify({
                "error": "Unsupported request parameters."
            }), 400

        # Use seven days as the default forecast horizon.
        forecast_days = payload.get("forecast_days", 7)

        # Validate the forecast duration.
        if (
            type(forecast_days) is not int
            or not 1 <= forecast_days <= 7
        ):
            return jsonify({
                "error": (
                    "forecast_days must be an integer "
                    "between 1 and 7."
                )
            }), 400

        # Load the trained model.
        artifact = load_model()
        model = artifact["model"]

        # Generate predictions.
        predictions = model.forecast(
            steps=forecast_days
        )

        values = np.asarray(
            predictions,
            dtype=float,
        )

        # Validate model predictions.
        if not np.isfinite(values).all():
            raise ValueError("Invalid forecast values.")

        if len(values) != forecast_days:
            raise ValueError("Incorrect forecast length.")

        if (values <= 0).any():
            raise ValueError("Invalid forecast prices.")

        # Generate the corresponding forecast dates.
        last_date = pd.Timestamp(
            artifact["last_date"]
        )

        forecast_dates = pd.date_range(
            start=last_date + pd.Timedelta(days=1),
            periods=forecast_days,
            freq="D",
        )

        forecast = []

        for date, price in zip(
            forecast_dates,
            values,
        ):
            forecast.append({
                "date": date.strftime("%Y-%m-%d"),
                "predicted_close": round(float(price), 2),
            })

        # Return the prediction response.
        return jsonify({
            "symbol": "BTC-USD",
            "currency": "USD",
            "model_version": artifact["model_version"],
            "forecast_days": forecast_days,
            "predictions": forecast,
        }), 200

    except Exception:
        app.logger.exception("Prediction failed.")

        return jsonify({
            "error": "Internal server error."
        }), 500


@app.route("/metrics", methods=["GET"])
def metrics():
    try:
        artifact = load_model()

        return jsonify(
            artifact["metrics"]
        ), 200

    except Exception:
        app.logger.exception("Metrics request failed.")

        return jsonify({
            "error": "Unable to retrieve metrics."
        }), 500


@app.route("/reload", methods=["POST"])
def reload_model():
    """Reload the registered production forecasting model."""
    supplied_token = request.headers.get("X-Reload-Token", "")

    if not MODEL_RELOAD_TOKEN:
        return jsonify(
            {"error": "Model reload is not configured."}
        ), 503

    if not hmac.compare_digest(
        supplied_token,
        MODEL_RELOAD_TOKEN,
    ):
        return jsonify(
            {"error": "Unauthorized model reload request."}
        ), 401

    try:
        artifact = load_model()

        return jsonify(
            {
                "status": "success",
                "message": "Production model loaded.",
                "model_version": artifact["model_version"],
            }
        ), 200

    except Exception:
        app.logger.exception("Model reload failed")

        return jsonify(
            {"error": "Unable to reload production model."}
        ), 500


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5000")),
        debug=False,
        threaded=False,
    )
