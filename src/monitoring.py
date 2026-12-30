"""Structured JSONL inference logging and monitoring metrics aggregation."""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.config import INFERENCE_LOG_PATH, LOGS_DIR, PRIORITIES, ROUTING_QUEUES


class InferenceMonitor:
    """Thread-safe JSONL logger and aggregator for RouteGuard predictions."""

    def __init__(self, log_path: Path = INFERENCE_LOG_PATH) -> None:
        self.log_path = log_path
        self._lock = threading.Lock()
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.log_path.exists():
            self.log_path.touch()

    def record_prediction(
        self,
        request_id: str,
        priority_prediction: str,
        recommended_department: str,
        priority_confidence: float,
        queue_confidence: float,
        model_version: str,
        inference_latency_ms: float,
        input_metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Append a successful prediction record to logs/inference.jsonl."""
        entry = {
            "request_id": request_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "priority_prediction": priority_prediction,
            "recommended_department": recommended_department,
            "confidence": {
                "priority": round(float(priority_confidence), 4),
                "routing_queue": round(float(queue_confidence), 4),
            },
            "model_version": model_version,
            "inference_latency_ms": round(float(inference_latency_ms), 3),
            "error": None,
            "input_metadata": input_metadata or {},
        }
        self._append_entry(entry)
        return entry

    def record_error(
        self,
        request_id: str,
        error_message: str,
        model_version: Optional[str] = None,
        inference_latency_ms: float = 0.0,
        input_metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Append an error record to logs/inference.jsonl."""
        entry = {
            "request_id": request_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "priority_prediction": None,
            "recommended_department": None,
            "confidence": None,
            "model_version": model_version,
            "inference_latency_ms": round(float(inference_latency_ms), 3),
            "error": error_message,
            "input_metadata": input_metadata or {},
        }
        self._append_entry(entry)
        return entry

    def _append_entry(self, entry: Dict[str, Any]) -> None:
        line = json.dumps(entry)
        with self._lock:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.log_path, "a", encoding="utf-8") as file_obj:
                file_obj.write(line + "\n")

    def read_logs(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Read parsed entries from the JSONL log file."""
        with self._lock:
            if not self.log_path.exists():
                return []
            with open(self.log_path, "r", encoding="utf-8") as file_obj:
                lines = [line.strip() for line in file_obj if line.strip()]

        entries: List[Dict[str, Any]] = []
        for line in lines:
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue

        if limit is not None and limit > 0:
            return entries[-limit:]
        return entries

    def get_metrics(self, recent_limit: int = 50) -> Dict[str, Any]:
        """Compute monitoring aggregates from recorded JSONL entries."""
        entries = self.read_logs()

        priority_dist = {label: 0 for label in PRIORITIES}
        queue_dist = {label: 0 for label in ROUTING_QUEUES}

        total_predictions = 0
        error_count = 0
        latencies: List[float] = []
        priority_confidences: List[float] = []
        queue_confidences: List[float] = []

        for entry in entries:
            if entry.get("error"):
                error_count += 1
                continue

            total_predictions += 1
            prio = entry.get("priority_prediction")
            queue = entry.get("recommended_department")
            if prio in priority_dist:
                priority_dist[prio] += 1
            if queue in queue_dist:
                queue_dist[queue] += 1

            latency = entry.get("inference_latency_ms")
            if isinstance(latency, (int, float)):
                latencies.append(float(latency))

            conf = entry.get("confidence") or {}
            if isinstance(conf.get("priority"), (int, float)):
                priority_confidences.append(float(conf["priority"]))
            if isinstance(conf.get("routing_queue"), (int, float)):
                queue_confidences.append(float(conf["routing_queue"]))

        avg_latency = round(sum(latencies) / len(latencies), 3) if latencies else 0.0
        avg_prio_conf = (
            round(sum(priority_confidences) / len(priority_confidences), 4)
            if priority_confidences
            else 0.0
        )
        avg_queue_conf = (
            round(sum(queue_confidences) / len(queue_confidences), 4)
            if queue_confidences
            else 0.0
        )

        recent = list(reversed(entries[-recent_limit:]))
        return {
            "total_predictions": total_predictions,
            "error_count": error_count,
            "average_latency_ms": avg_latency,
            "average_priority_confidence": avg_prio_conf,
            "average_queue_confidence": avg_queue_conf,
            "priority_distribution": priority_dist,
            "queue_distribution": queue_dist,
            "recent_predictions": recent,
        }


def get_default_monitor() -> InferenceMonitor:
    """Create default InferenceMonitor instance."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    return InferenceMonitor(log_path=INFERENCE_LOG_PATH)
