import os
from pathlib import Path

import pandas as pd
import yfinance as yf


DATA_DIR = Path(os.getenv("DATA_DIR", "data"))
RAW_DATA_PATH = DATA_DIR / "raw" / "btc_usd.csv"


def fetch_data():
    print("Downloading historical Bitcoin data...")

    today = pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d")

    data = yf.download(
        "BTC-USD",
        start="2023-01-01",
        end=today,
        interval="1d",
        auto_adjust=False,
        progress=False,
    )

    if data.empty:
        raise ValueError("No Bitcoin data was downloaded.")

    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)

    data = data.reset_index()

    data = data[
        ["Date", "Open", "High", "Low", "Close", "Volume"]
    ]

    RAW_DATA_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    data.to_csv(RAW_DATA_PATH, index=False)

    print(f"Downloaded {len(data)} records.")
    print(f"Data saved to: {RAW_DATA_PATH}")

    return RAW_DATA_PATH


if __name__ == "__main__":
    fetch_data()
