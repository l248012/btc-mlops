import json
import os
import pickle
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import (
    mean_absolute_error,
    mean_absolute_percentage_error,
    mean_squared_error,
)
from statsmodels.tsa.arima.model import ARIMA


DATA_DIR = Path(os.getenv("DATA_DIR", "data"))
MODEL_DIR = Path(os.getenv("MODEL_DIR", "models"))

DATA_PATH = DATA_DIR / "processed" / "btc_processed.csv"

MODEL_PATH = MODEL_DIR / "model.pkl"
METRICS_PATH = MODEL_DIR / "metrics.json"

FORECAST_DAYS = 7
ARIMA_ORDER = (1, 1, 1)


def train_model():
    print("Loading processed Bitcoin data...")

    data = pd.read_csv(
        DATA_PATH,
        parse_dates=["Date"],
    )

    # Prepare the daily time series.
    data = data.set_index("Date").sort_index()
    data = data.asfreq("D")

    close_prices = data["Close"]

    # Validate training data.
    if len(close_prices) < 60:
        raise ValueError("Insufficient training data.")

    if not np.isfinite(close_prices).all():
        raise ValueError("Invalid closing prices.")

    if (close_prices <= 0).any():
        raise ValueError("Closing prices must be positive.")

    # Chronological train-test split.
    train = close_prices.iloc[:-FORECAST_DAYS]
    test = close_prices.iloc[-FORECAST_DAYS:]

    print(f"Total records: {len(close_prices)}")
    print(f"Training records: {len(train)}")
    print(f"Testing records: {len(test)}")

    print(f"Training start: {train.index[0].date()}")
    print(f"Training end: {train.index[-1].date()}")

    print(f"Testing start: {test.index[0].date()}")
    print(f"Testing end: {test.index[-1].date()}")

    # Train the evaluation model.
    print("Training evaluation ARIMA model...")

    evaluation_model = ARIMA(
        train,
        order=ARIMA_ORDER,
    ).fit()

    # Forecast the seven-day test window.
    predictions = evaluation_model.forecast(
        steps=FORECAST_DAYS
    )

    actual = test.to_numpy()
    predicted = predictions.to_numpy()

    if not np.isfinite(predicted).all():
        raise ValueError("Invalid evaluation predictions.")

    # Calculate evaluation metrics.
    mae = mean_absolute_error(actual, predicted)

    rmse = np.sqrt(
        mean_squared_error(actual, predicted)
    )

    mape = mean_absolute_percentage_error(
        actual,
        predicted,
    ) * 100

    # Generate a unique model version.
    model_version = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d-%H%M%S-%f")

    metrics = {
        "model_version": model_version,
        "model_type": "ARIMA",
        "arima_order": list(ARIMA_ORDER),
        "mae": round(float(mae), 4),
        "rmse": round(float(rmse), 4),
        "mape": round(float(mape), 4),
        "test_days": FORECAST_DAYS,
        "training_samples": len(train),
        "last_data_date": str(
            close_prices.index[-1].date()
        ),
    }

    # Display actual versus predicted test prices.
    comparison = pd.DataFrame({
        "Date": test.index.strftime("%Y-%m-%d"),
        "Actual": actual,
        "Predicted": predicted,
    })

    print("\nEvaluation results:")
    print(
        comparison.round(2).to_string(index=False)
    )

    print("\nModel metrics:")
    print(json.dumps(metrics, indent=4))

    # Retrain using the complete dataset.
    print("\nRetraining model on complete dataset...")

    final_model = ARIMA(
        close_prices,
        order=ARIMA_ORDER,
    ).fit()

    # Verify the final model can forecast.
    forecast = final_model.forecast(
        steps=FORECAST_DAYS
    )

    if not np.isfinite(forecast).all():
        raise ValueError("Invalid final model forecast.")

    # Package model and metadata.
    artifact = {
        "model": final_model,
        "model_version": model_version,
        "last_date": str(
            close_prices.index[-1].date()
        ),
        "metrics": metrics,
    }

    # Create model output directory.
    MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Save model using atomic file replacement.
    temporary_path = MODEL_PATH.with_suffix(".tmp")

    with open(temporary_path, "wb") as file:
        pickle.dump(artifact, file)

    temporary_path.replace(MODEL_PATH)

    # Save evaluation metrics.
    with open(METRICS_PATH, "w") as file:
        json.dump(metrics, file, indent=4)

    print("\nModel training completed successfully.")
    print(f"Model saved to: {MODEL_PATH}")
    print(f"Metrics saved to: {METRICS_PATH}")

    print("\nNext seven-day forecast:")
    print(forecast.round(2).to_string())

    return metrics


if __name__ == "__main__":
    train_model()
