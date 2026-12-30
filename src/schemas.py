"""Pydantic request and response schemas for the RouteGuard API."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator

CustomerTierLiteral = Literal["Free", "Standard", "Pro", "Enterprise"]
ChannelLiteral = Literal["Email", "Chat", "Phone", "Portal", "API"]


class TicketPredictRequest(BaseModel):
    """Incoming helpdesk ticket payload for classification."""

    subject: str = Field(..., min_length=3, max_length=300, description="Ticket subject line")
    description: str = Field(..., min_length=5, max_length=5000, description="Detailed ticket description")
    customer_tier: CustomerTierLiteral = Field(..., description="Customer subscription tier")
    past_escalations: int = Field(..., ge=0, le=100, description="Number of previous escalations")
    hours_since_reply: float = Field(..., ge=0.0, le=8760.0, description="Hours since last support reply")
    channel: ChannelLiteral = Field(..., description="Support intake channel")

    @field_validator("subject", "description")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank or whitespace only")
        return cleaned


class ConfidenceScores(BaseModel):
    """Probability confidence breakdown for priority and department predictions."""

    priority: float = Field(..., ge=0.0, le=1.0)
    routing_queue: float = Field(..., ge=0.0, le=1.0)
    priority_probabilities: Dict[str, float]
    department_probabilities: Dict[str, float]


class TicketPredictResponse(BaseModel):
    """Structured ticket classification prediction response."""

    request_id: str
    priority_prediction: str
    recommended_department: str
    confidence_scores: ConfidenceScores
    model_version: str
    inference_latency_ms: float = Field(..., ge=0.0)


class HealthResponse(BaseModel):
    """System health status response."""

    status: str
    backend_status: str
    model_status: str
    mlflow_status: str
    app_name: str
    app_version: str
    model_version: Optional[str] = None
    mlflow_tracking_uri: str
    mlflow_ui_url: str
    uptime_seconds: float


class ModelInfoResponse(BaseModel):
    """Trained model metadata, metrics, and four-model comparison."""

    model_version: str
    app_version: str
    trained_at: str
    experiment_name: str
    experiment_id: str
    dataset: Dict[str, Any]
    targets: Dict[str, Any]


class MonitoringMetricsResponse(BaseModel):
    """Aggregated monitoring statistics and recent inference logs."""

    total_predictions: int
    error_count: int
    average_latency_ms: float
    average_priority_confidence: float
    average_queue_confidence: float
    priority_distribution: Dict[str, int]
    queue_distribution: Dict[str, int]
    recent_predictions: List[Dict[str, Any]]


class ExperimentsResponse(BaseModel):
    """MLflow experiment tracking runs and selected model summary."""

    experiment_name: str
    experiment_id: Optional[str]
    mlflow_tracking_uri: str
    mlflow_ui_url: str
    mlflow_status: str
    total_runs: int
    runs: List[Dict[str, Any]]
    selected_models: Dict[str, Any]
