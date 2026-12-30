#!/usr/bin/env bash
set -euo pipefail

echo "=== RouteGuard MLOps Startup ==="

if [ ! -f "data/tickets.csv" ]; then
  echo "[1/4] Generating synthetic dataset (1,500 tickets)..."
  python -m src.data_generator
fi

if [ ! -f "models/model_manifest.json" ]; then
  echo "[2/4] Training models and logging MLflow experiments..."
  python -m src.train
fi

echo "[3/4] Starting MLflow UI on http://localhost:5000 ..."
mlflow ui --backend-store-uri ./mlruns --host 0.0.0.0 --port 5000 &
MLFLOW_PID=$!

echo "[4/4] Starting FastAPI backend on http://localhost:8000 ..."
uvicorn src.api:app --host 0.0.0.0 --port 8000 &
API_PID=$!

echo "Starting React frontend on http://localhost:5173 ..."
cd frontend
npm run dev -- --host 0.0.0.0 --port 5173 &
FE_PID=$!

trap 'kill $MLFLOW_PID $API_PID $FE_PID 2>/dev/null || true' EXIT
wait
