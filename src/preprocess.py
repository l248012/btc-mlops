import os
from pathlib import Path

import pandas as pd


DATA_DIR = Path(os.getenv("DATA_DIR", "data"))

RAW_DATA_PATH = DATA_DIR / "raw" / "btc_usd.csv"

PROCESSED_DATA_PATH = (
    DATA_DIR / "processed" / "btc_processed.csv"
)


def preprocess_data():
    print("Preprocessing Bitcoin data...")

    data = pd.read_csv(RAW_DATA_PATH)

    print(f"Raw records: {len(data)}")

    # Convert Date column to datetime.
    data["Date"] = pd.to_datetime(data["Date"])

    # Sort records chronologically.
    data = data.sort_values("Date")

    # Remove duplicate dates.
    data = data.drop_duplicates(subset=["Date"])

    # Remove missing values.
    data = data.dropna()

    # Ensure consistent daily frequency.
    data = data.set_index("Date").asfreq("D")

    if data["Close"].isna().any():
        raise ValueError("Missing daily price records.")

    # Calculate 7-day moving average.
    data["MA_7"] = data["Close"].rolling(
        window=7
    ).mean()

    # Calculate 30-day moving average.
    data["MA_30"] = data["Close"].rolling(
        window=30
    ).mean()

    # Calculate 7-day rolling volatility.
    data["Volatility_7"] = (
        data["Close"]
        .pct_change()
        .rolling(window=7)
        .std()
    )

    # Remove initial rows with incomplete indicators.
    data = data.dropna().reset_index()

    # Create output directory if required.
    PROCESSED_DATA_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Save processed dataset.
    data.to_csv(PROCESSED_DATA_PATH, index=False)

    print(f"Processed records: {len(data)}")
    print(f"Total columns: {len(data.columns)}")
    print(f"Data saved to: {PROCESSED_DATA_PATH}")

    return PROCESSED_DATA_PATH


if __name__ == "__main__":
    preprocess_data()
