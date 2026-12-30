"""API integration tests for FastAPI endpoints, validation, and monitoring."""

import pytest
from fastapi.testclient import TestClient

from src.api import create_app
from src.config import PRIORITIES, ROUTING_QUEUES
from src.data_generator import save_dataset
from src.monitoring import InferenceMonitor
from src.predictor import RouteGuardPredictor
from src.train import run_training_pipeline


@pytest.fixture(scope="module")
def api_client(tmp_path_factory):
    base_dir = tmp_path_factory.mktemp("routeguard_api")
    dataset_path = base_dir / "tickets.csv"
    models_dir = base_dir / "models"
    manifest_path = models_dir / "model_manifest.json"
    mlflow_dir = base_dir / "mlruns"
    log_path = base_dir / "logs" / "inference.jsonl"

    save_dataset(output_path=dataset_path)
    run_training_pipeline(
        dataset_path=dataset_path,
        models_dir=models_dir,
        manifest_path=manifest_path,
        mlflow_tracking_uri=f"file:///{mlflow_dir.as_posix()}",
    )

    predictor = RouteGuardPredictor(
        priority_model_path=models_dir / "priority_model.joblib",
        queue_model_path=models_dir / "queue_model.joblib",
        manifest_path=manifest_path,
    )
    monitor = InferenceMonitor(log_path=log_path)
    app = create_app(predictor=predictor, monitor=monitor)

    with TestClient(app) as client:
        yield client, log_path


def test_health_endpoint(api_client):
    client, _ = api_client
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "healthy"
    assert body["backend_status"] == "healthy"
    assert body["model_status"] == "healthy"
    assert body["model_version"] is not None


def test_model_info_endpoint(api_client):
    client, _ = api_client
    resp = client.get("/model-info")
    assert resp.status_code == 200
    body = resp.json()
    assert body["dataset"]["total_rows"] == 1500
    assert len(body["targets"]["priority"]["candidates"]) == 4
    assert len(body["targets"]["routing_queue"]["candidates"]) == 4


def test_predict_valid_and_response_structure(api_client):
    client, log_path = api_client
    payload = {
        "subject": "Duplicate charge on invoice #77210",
        "description": "Our finance team noticed an unexpected charge of $950 on invoice #77210.",
        "customer_tier": "Pro",
        "past_escalations": 1,
        "hours_since_reply": 10.5,
        "channel": "Email",
    }
    resp = client.post("/predict", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["request_id"].startswith("req-")
    assert body["priority_prediction"] in PRIORITIES
    assert body["recommended_department"] in ROUTING_QUEUES
    assert 0.0 <= body["confidence_scores"]["priority"] <= 1.0
    assert 0.0 <= body["confidence_scores"]["routing_queue"] <= 1.0
    assert body["inference_latency_ms"] >= 0.0
    assert body["model_version"].startswith("rg-")
    assert log_path.exists()
    assert len(log_path.read_text(encoding="utf-8").strip().splitlines()) >= 1


def test_predict_invalid_input_returns_422(api_client):
    client, _ = api_client
    invalid_payload = {
        "subject": "x",
        "description": "   ",
        "customer_tier": "InvalidTier",
        "past_escalations": -3,
        "hours_since_reply": -1.0,
        "channel": "SmokeSignal",
    }
    resp = client.post("/predict", json=invalid_payload)
    assert resp.status_code == 422
    body = resp.json()
    assert "request_id" in body


def test_metrics_and_experiments_endpoints(api_client):
    client, _ = api_client
    metrics_resp = client.get("/metrics")
    assert metrics_resp.status_code == 200
    metrics_body = metrics_resp.json()
    assert metrics_body["total_predictions"] >= 1
    assert metrics_body["error_count"] >= 1

    exp_resp = client.get("/experiments")
    assert exp_resp.status_code == 200
    exp_body = exp_resp.json()
    assert exp_body["experiment_name"] == "RouteGuard-Ticket-Triage"
