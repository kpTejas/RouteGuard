"""FastAPI backend application for RouteGuard MLOps."""

from __future__ import annotations

import os
import time
import uuid
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional

import mlflow
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from mlflow.tracking import MlflowClient

from src.config import (
    APP_NAME,
    APP_VERSION,
    EXPERIMENT_NAME,
    MLFLOW_TRACKING_URI,
    MLFLOW_UI_URL,
)
from src.monitoring import InferenceMonitor, get_default_monitor
from src.predictor import RouteGuardPredictor
from src.schemas import (
    ExperimentsResponse,
    HealthResponse,
    ModelInfoResponse,
    MonitoringMetricsResponse,
    TicketPredictRequest,
    TicketPredictResponse,
)


def _check_mlflow_status(tracking_uri: str = MLFLOW_TRACKING_URI) -> Dict[str, Any]:
    """Query MLflow tracking store and return status plus runs."""
    try:
        mlflow.set_tracking_uri(tracking_uri)
        client = MlflowClient(tracking_uri=tracking_uri)
        experiment = client.get_experiment_by_name(EXPERIMENT_NAME)
        if experiment is None:
            return {
                "status": "no_experiment",
                "experiment_id": None,
                "runs": [],
            }

        runs = client.search_runs(
            experiment_ids=[experiment.experiment_id],
            order_by=["attributes.start_time DESC"],
            max_results=50,
        )

        formatted_runs: List[Dict[str, Any]] = []
        for run in runs:
            formatted_runs.append(
                {
                    "run_id": run.info.run_id,
                    "run_name": run.info.run_name,
                    "status": run.info.status,
                    "start_time": run.info.start_time,
                    "end_time": run.info.end_time,
                    "params": dict(run.data.params),
                    "metrics": {k: round(float(v), 4) for k, v in run.data.metrics.items()},
                }
            )

        return {
            "status": "connected",
            "experiment_id": experiment.experiment_id,
            "runs": formatted_runs,
        }
    except Exception as exc:
        return {
            "status": f"error: {exc}",
            "experiment_id": None,
            "runs": [],
        }


def create_app(
    predictor: Optional[RouteGuardPredictor] = None,
    monitor: Optional[InferenceMonitor] = None,
) -> FastAPI:
    """Create and configure the RouteGuard FastAPI application."""

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        application.state.started_at = time.time()
        if getattr(application.state, "predictor", None) is None:
            application.state.predictor = RouteGuardPredictor()
        if getattr(application.state, "monitor", None) is None:
            application.state.monitor = get_default_monitor()
        yield

    application = FastAPI(
        title="RouteGuard MLOps API",
        description="Containerized helpdesk ticket triage classification API with MLflow and monitoring.",
        version=APP_VERSION,
        lifespan=lifespan,
    )

    application.state.started_at = time.time()
    application.state.predictor = predictor
    application.state.monitor = monitor

    allowed_origins = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
    ).split(",")

    application.add_middleware(
        CORSMiddleware,
        allow_origins=[origin.strip() for origin in allowed_origins if origin.strip()],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def _get_predictor() -> RouteGuardPredictor:
        if application.state.predictor is None:
            application.state.predictor = RouteGuardPredictor()
        return application.state.predictor

    def _get_monitor() -> InferenceMonitor:
        if application.state.monitor is None:
            application.state.monitor = get_default_monitor()
        return application.state.monitor

    @application.middleware("http")
    async def attach_request_id(request: Request, call_next):
        req_id = request.headers.get("X-Request-ID") or f"req-{uuid.uuid4().hex[:12]}"
        request.state.request_id = req_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = req_id
        return response

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        req_id = getattr(request.state, "request_id", f"req-{uuid.uuid4().hex[:12]}")
        if request.url.path == "/predict":
            pred = _get_predictor()
            mon = _get_monitor()
            mon.record_error(
                request_id=req_id,
                error_message=f"Validation error: {exc.errors()}",
                model_version=pred.model_version,
            )
        return JSONResponse(
            status_code=422,
            content={
                "request_id": req_id,
                "error": "Validation Error",
                "detail": exc.errors(),
            },
        )

    @application.get("/", tags=["Root"])
    async def root():
        return {
            "service": APP_NAME,
            "version": APP_VERSION,
            "docs": "/docs",
            "health": "/health",
        }

    @application.get("/health", response_model=HealthResponse, tags=["System"])
    async def health():
        pred = _get_predictor()
        if not pred.is_ready:
            pred.load()

        mlflow_info = _check_mlflow_status()
        model_status = "healthy" if pred.is_ready else "not_loaded"
        mlflow_status = mlflow_info["status"]
        overall_status = "healthy" if pred.is_ready else "degraded"

        return HealthResponse(
            status=overall_status,
            backend_status="healthy",
            model_status=model_status,
            mlflow_status=mlflow_status,
            app_name=APP_NAME,
            app_version=APP_VERSION,
            model_version=pred.model_version,
            mlflow_tracking_uri=MLFLOW_TRACKING_URI,
            mlflow_ui_url=MLFLOW_UI_URL,
            uptime_seconds=round(time.time() - application.state.started_at, 2),
        )

    @application.get("/model-info", response_model=ModelInfoResponse, tags=["Models"])
    async def model_info():
        pred = _get_predictor()
        if not pred.is_ready:
            pred.load()
        if not pred.is_ready or pred.manifest is None:
            raise HTTPException(
                status_code=503,
                detail="Model artifacts and manifest are not available. Run training first.",
            )

        manifest = pred.manifest
        return ModelInfoResponse(
            model_version=manifest["model_version"],
            app_version=manifest["app_version"],
            trained_at=manifest["trained_at"],
            experiment_name=manifest["experiment_name"],
            experiment_id=str(manifest["experiment_id"]),
            dataset=manifest["dataset"],
            targets=manifest["targets"],
        )

    @application.post("/predict", response_model=TicketPredictResponse, tags=["Inference"])
    async def predict(request: Request, payload: TicketPredictRequest):
        req_id = getattr(request.state, "request_id", f"req-{uuid.uuid4().hex[:12]}")
        pred = _get_predictor()
        mon = _get_monitor()

        if not pred.is_ready:
            pred.load()

        input_meta = {
            "subject": payload.subject,
            "customer_tier": payload.customer_tier,
            "channel": payload.channel,
            "past_escalations": payload.past_escalations,
            "hours_since_reply": payload.hours_since_reply,
        }

        try:
            result = pred.predict(payload)
            mon.record_prediction(
                request_id=req_id,
                priority_prediction=result["priority_prediction"],
                recommended_department=result["recommended_department"],
                priority_confidence=result["confidence_scores"]["priority"],
                queue_confidence=result["confidence_scores"]["routing_queue"],
                model_version=result["model_version"],
                inference_latency_ms=result["inference_latency_ms"],
                input_metadata=input_meta,
            )
            return TicketPredictResponse(
                request_id=req_id,
                priority_prediction=result["priority_prediction"],
                recommended_department=result["recommended_department"],
                confidence_scores=result["confidence_scores"],
                model_version=result["model_version"],
                inference_latency_ms=result["inference_latency_ms"],
            )
        except Exception as exc:
            mon.record_error(
                request_id=req_id,
                error_message=str(exc),
                model_version=pred.model_version,
                input_metadata=input_meta,
            )
            raise HTTPException(
                status_code=500,
                detail={"request_id": req_id, "error": str(exc)},
            ) from exc

    @application.get("/metrics", response_model=MonitoringMetricsResponse, tags=["Monitoring"])
    async def metrics():
        mon = _get_monitor()
        return MonitoringMetricsResponse(**mon.get_metrics(recent_limit=50))

    @application.get("/experiments", response_model=ExperimentsResponse, tags=["MLflow"])
    async def experiments():
        pred = _get_predictor()
        if not pred.is_ready:
            pred.load()

        mlflow_info = _check_mlflow_status()
        selected_models: Dict[str, Any] = {}
        if pred.manifest and "targets" in pred.manifest:
            for target_name, target_data in pred.manifest["targets"].items():
                selected_models[target_name] = target_data.get("selected_model")

        return ExperimentsResponse(
            experiment_name=EXPERIMENT_NAME,
            experiment_id=mlflow_info["experiment_id"],
            mlflow_tracking_uri=MLFLOW_TRACKING_URI,
            mlflow_ui_url=MLFLOW_UI_URL,
            mlflow_status=mlflow_info["status"],
            total_runs=len(mlflow_info["runs"]),
            runs=mlflow_info["runs"],
            selected_models=selected_models,
        )

    return application


app = create_app()
