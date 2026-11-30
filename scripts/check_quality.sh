#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

echo "=========================================="
echo "Bitcoin Forecasting - Quality Checks"
echo "=========================================="

echo ""
echo "[1/3] Checking Python dependencies..."
python -m pip check

echo ""
echo "[2/3] Running Flake8 linting..."
python -m flake8 .

echo ""
echo "[3/3] Running Pytest unit tests..."
python -m pytest

echo ""
echo "=========================================="
echo "ALL QUALITY CHECKS PASSED"
echo "=========================================="