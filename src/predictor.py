"""Model loading and real-time inference service for RouteGuard."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Dict, Optional

import joblib
import pandas as pd

from src.config import MANIFEST_PATH, PRIORITY_MODEL_PATH, QUEUE_MODEL_PATH
from src.schemas import TicketPredictRequest


class RouteGuardPredictor:
    """Loads persisted scikit-learn pipelines and runs ticket classification."""

    def __init__(
        self,
        priority_model_path: Path = PRIORITY_MODEL_PATH,
        queue_model_path: Path = QUEUE_MODEL_PATH,
        manifest_path: Path = MANIFEST_PATH,
    ) -> None:
        self.priority_model_path = priority_model_path
        self.queue_model_path = queue_model_path
        self.manifest_path = manifest_path
        self.priority_model = None
        self.queue_model = None
        self.manifest: Optional[Dict[str, Any]] = None
        self.load()

    def load(self) -> None:
        """Load trained joblib pipelines and manifest from disk."""
        if (
            self.priority_model_path.exists()
            and self.queue_model_path.exists()
            and self.manifest_path.exists()
        ):
            self.priority_model = joblib.load(self.priority_model_path)
            self.queue_model = joblib.load(self.queue_model_path)
            self.manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        else:
            self.priority_model = None
            self.queue_model = None
            self.manifest = None

    @property
    def is_ready(self) -> bool:
        return (
            self.priority_model is not None
            and self.queue_model is not None
            and self.manifest is not None
        )

    @property
    def model_version(self) -> Optional[str]:
        if self.manifest:
            return str(self.manifest.get("model_version"))
        return None

    def predict(self, payload: TicketPredictRequest) -> Dict[str, Any]:
        """Predict ticket priority, routing queue, and confidence probabilities."""
        if not self.is_ready:
            raise RuntimeError(
                "Trained models are not loaded. Run `python -m src.train` before inference."
            )

        start = time.perf_counter()

        input_df = pd.DataFrame(
            [
                {
                    "subject": payload.subject,
                    "description": payload.description,
                    "customer_tier": payload.customer_tier,
                    "channel": payload.channel,
                    "past_escalations": payload.past_escalations,
                    "hours_since_reply": payload.hours_since_reply,
                }
            ]
        )

        prio_pred = str(self.priority_model.predict(input_df)[0])
        queue_pred = str(self.queue_model.predict(input_df)[0])

        prio_classes = [str(c) for c in self.priority_model.classes_]
        prio_probs_raw = self.priority_model.predict_proba(input_df)[0]
        prio_probs = {
            cls: round(float(prob), 4) for cls, prob in zip(prio_classes, prio_probs_raw)
        }

        queue_classes = [str(c) for c in self.queue_model.classes_]
        queue_probs_raw = self.queue_model.predict_proba(input_df)[0]
        queue_probs = {
            cls: round(float(prob), 4) for cls, prob in zip(queue_classes, queue_probs_raw)
        }

        latency_ms = round((time.perf_counter() - start) * 1000.0, 3)

        return {
            "priority_prediction": prio_pred,
            "recommended_department": queue_pred,
            "confidence_scores": {
                "priority": prio_probs.get(prio_pred, max(prio_probs.values())),
                "routing_queue": queue_probs.get(queue_pred, max(queue_probs.values())),
                "priority_probabilities": prio_probs,
                "department_probabilities": queue_probs,
            },
            "model_version": self.model_version or "unknown",
            "inference_latency_ms": latency_ms,
        }
