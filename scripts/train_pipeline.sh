#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

echo "=========================================="
echo "Bitcoin Forecasting - Training Pipeline"
echo "=========================================="

echo ""
echo "[1/3] Fetching historical Bitcoin data..."
python -m src.etl_fetch

echo ""
echo "[2/3] Preprocessing historical data..."
python -m src.preprocess

echo ""
echo "[3/3] Training ARIMA forecasting model..."
python -m src.train_forecast

echo ""
echo "=========================================="
echo "TRAINING PIPELINE COMPLETED SUCCESSFULLY"
echo "=========================================="