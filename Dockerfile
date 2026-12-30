FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ROUTEGUARD_DATA_DIR=/app/data \
    ROUTEGUARD_MODELS_DIR=/app/models \
    ROUTEGUARD_LOGS_DIR=/app/logs \
    ROUTEGUARD_MLFLOW_DIR=/app/mlruns \
    MLFLOW_TRACKING_URI=file:///app/mlruns \
    MLFLOW_UI_URL=http://localhost:5000

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY tests ./tests
COPY .flake8 .

RUN mkdir -p /app/data /app/models /app/logs /app/mlruns && \
    python -m src.data_generator && \
    python -m src.train

EXPOSE 8000

CMD ["sh", "-c", "if [ ! -f /app/data/tickets.csv ]; then python -m src.data_generator; fi && if [ ! -f /app/models/model_manifest.json ]; then python -m src.train; fi && uvicorn src.api:app --host 0.0.0.0 --port 8000"]
