"""Central configuration for RouteGuard MLOps system."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("ROUTEGUARD_DATA_DIR", BASE_DIR / "data"))
MODELS_DIR = Path(os.getenv("ROUTEGUARD_MODELS_DIR", BASE_DIR / "models"))
LOGS_DIR = Path(os.getenv("ROUTEGUARD_LOGS_DIR", BASE_DIR / "logs"))
MLFLOW_DIR = Path(os.getenv("ROUTEGUARD_MLFLOW_DIR", BASE_DIR / "mlruns"))

DATASET_PATH = DATA_DIR / "tickets.csv"
MANIFEST_PATH = MODELS_DIR / "model_manifest.json"
PRIORITY_MODEL_PATH = MODELS_DIR / "priority_model.joblib"
QUEUE_MODEL_PATH = MODELS_DIR / "queue_model.joblib"
INFERENCE_LOG_PATH = LOGS_DIR / "inference.jsonl"

RANDOM_SEED = 42
DATASET_SIZE = 1500
TRAIN_SIZE = 1200
TEST_SIZE = 300

APP_NAME = "RouteGuard"
APP_VERSION = "1.0.0"
EXPERIMENT_NAME = "RouteGuard-Ticket-Triage"

DEFAULT_MLFLOW_URI = f"file:///{MLFLOW_DIR.as_posix()}"
MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", DEFAULT_MLFLOW_URI)
MLFLOW_UI_URL = os.getenv("MLFLOW_UI_URL", "http://localhost:5000")

CUSTOMER_TIERS = ["Free", "Standard", "Pro", "Enterprise"]
CHANNELS = ["Email", "Chat", "Phone", "Portal", "API"]
PRIORITIES = ["Low", "Medium", "High", "Critical"]
ROUTING_QUEUES = ["Technical", "Billing", "Account", "General"]

TIER_RISK_MAP = {
    "Free": 1.0,
    "Standard": 1.5,
    "Pro": 2.2,
    "Enterprise": 3.0,
}
