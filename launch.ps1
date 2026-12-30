# RouteGuard MLOps Windows Launcher
$ErrorActionPreference = "Stop"

if (-not (Test-Path "data/tickets.csv")) {
    .\.venv\Scripts\python.exe -m src.data_generator
}

if (-not (Test-Path "models/model_manifest.json")) {
    .\.venv\Scripts\python.exe -m src.train
}

Write-Host "Starting MLflow UI on http://localhost:5000 ..."
Start-Process -NoNewWindow -FilePath ".\.venv\Scripts\mlflow.exe" -ArgumentList "ui", "--backend-store-uri", "./mlruns", "--host", "0.0.0.0", "--port", "5000"

Write-Host "Starting FastAPI backend on http://localhost:8000 ..."
Start-Process -NoNewWindow -FilePath ".\.venv\Scripts\uvicorn.exe" -ArgumentList "src.api:app", "--host", "0.0.0.0", "--port", "8000"

Write-Host "Starting React frontend on http://localhost:5173 ..."
Set-Location frontend
npm run dev -- --host 0.0.0.0 --port 5173
