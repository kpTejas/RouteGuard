"""Tests for model training, evaluation selection, MLflow logging, and inference."""

import json

from src.config import PRIORITIES, ROUTING_QUEUES
from src.data_generator import save_dataset
from src.predictor import RouteGuardPredictor
from src.schemas import TicketPredictRequest
from src.train import run_training_pipeline


def test_training_pipeline_and_predictions(tmp_path):
    dataset_path = tmp_path / "tickets.csv"
    models_dir = tmp_path / "models"
    manifest_path = models_dir / "model_manifest.json"
    mlflow_dir = tmp_path / "mlruns"
    mlflow_uri = f"file:///{mlflow_dir.as_posix()}"

    save_dataset(output_path=dataset_path)

    manifest = run_training_pipeline(
        dataset_path=dataset_path,
        models_dir=models_dir,
        manifest_path=manifest_path,
        mlflow_tracking_uri=mlflow_uri,
    )

    assert manifest["dataset"]["total_rows"] == 1500
    assert manifest["dataset"]["train_rows"] == 1200
    assert manifest["dataset"]["test_rows"] == 300
    assert manifest_path.exists()
    assert (models_dir / "priority_model.joblib").exists()
    assert (models_dir / "queue_model.joblib").exists()

    saved_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for target in ("priority", "routing_queue"):
        candidates = saved_manifest["targets"][target]["candidates"]
        assert len(candidates) == 4
        selected_count = sum(1 for c in candidates if c["selected"])
        assert selected_count == 1
        winner = saved_manifest["targets"][target]["selected_model"]
        assert 0.0 <= winner["metrics"]["accuracy"] <= 1.0
        assert 0.0 <= winner["metrics"]["macro_f1"] <= 1.0

    predictor = RouteGuardPredictor(
        priority_model_path=models_dir / "priority_model.joblib",
        queue_model_path=models_dir / "queue_model.joblib",
        manifest_path=manifest_path,
    )
    assert predictor.is_ready

    req = TicketPredictRequest(
        subject="[URGENT] Production API outage 502 error",
        description="Complete production outage blocking ingest-api immediately.",
        customer_tier="Enterprise",
        past_escalations=3,
        hours_since_reply=18.0,
        channel="API",
    )
    result = predictor.predict(req)
    assert result["priority_prediction"] in PRIORITIES
    assert result["recommended_department"] in ROUTING_QUEUES
    assert 0.0 <= result["confidence_scores"]["priority"] <= 1.0
    assert 0.0 <= result["confidence_scores"]["routing_queue"] <= 1.0
    assert abs(sum(result["confidence_scores"]["priority_probabilities"].values()) - 1.0) < 0.02
    assert abs(sum(result["confidence_scores"]["department_probabilities"].values()) - 1.0) < 0.02
