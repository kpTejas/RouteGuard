# RouteGuard — Containerized MLOps System for Automated Helpdesk Ticket Classification

RouteGuard is an end-to-end MLOps platform that automatically classifies incoming helpdesk support tickets into **Priority** (`Low`, `Medium`, `High`, `Critical`) and **Routing Queue** (`Technical`, `Billing`, `Account`, `General`), with MLflow experiment tracking, structured JSONL inference monitoring, a FastAPI REST service, CI/CD automation, Docker packaging, and an enterprise React + TypeScript dashboard.

---

## Architecture

```text
+--------------------------+        REST / JSON        +-------------------------------+
|  React + TypeScript UI   |  <--------------------->  |        FastAPI Backend        |
|  Vite + Tailwind +       |   http://localhost:8000   |  /health  /model-info         |
|  Recharts (:5173)        |                           |  /predict /metrics            |
+--------------------------+                           |  /experiments                 |
                                                       +---------------+---------------+
                                                                       |
                                        +------------------------------+------------------------------+
                                        |                              |                              |
                                        v                              v                              v
                          +---------------------------+  +---------------------------+  +---------------------------+
                          |  Scikit-learn Pipelines   |  |  Structured Monitoring    |  |   MLflow Tracking Store   |
                          |  priority_model.joblib    |  |  logs/inference.jsonl     |  |   ./mlruns (:5000 UI)     |
                          |  queue_model.joblib       |  |  Latency, Confidence,     |  |   Experiment:             |
                          |  model_manifest.json      |  |  Distributions & Errors   |  |   RouteGuard-Ticket-Triage|
                          +---------------------------+  +---------------------------+  +---------------------------+
```

---

## Technology Stack

- **Backend & API**: Python 3.11 (Docker/CI) / 3.10+ local, FastAPI, Pydantic v2, Uvicorn
- **Machine Learning**: Scikit-learn, Pandas, NumPy, TF-IDF, ColumnTransformer, Joblib
- **MLOps & Quality**: MLflow (`RouteGuard-Ticket-Triage`), Docker, Docker Compose, GitHub Actions, Pytest, Flake8, Git
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide Icons

---

## Dataset Generation

`src/data_generator.py` generates **1,500** reproducible synthetic helpdesk tickets using `random_seed = 42` (`data/tickets.csv`):

- **Columns**: `ticket_id`, `subject`, `description`, `customer_tier`, `channel`, `past_escalations`, `hours_since_reply`, `priority`, `routing_queue`
- **Split**: `1,200` training records and `300` held-out testing records (`train_test_split` with `random_state=42` and stratification)
- **Domain Modeling**: Priority correlates with queue severity, customer SLA tier (`Free`, `Standard`, `Pro`, `Enterprise`), escalation history, waiting time, intake channel, and text urgency cues, with controlled stochasticity and cross-functional phrasing.

---

## Feature Engineering

`src/features.py` builds a modular `ColumnTransformer` combining:

1. **Text (`subject` + `description`)**: `CombinedTextExtractor` + `TfidfVectorizer(max_features=1800, ngram_range=(1, 2), stop_words="english", sublinear_tf=True)`
2. **Categorical (`customer_tier`, `channel`)**: `OneHotEncoder(handle_unknown="ignore")`
3. **Numerical (`past_escalations`, `hours_since_reply`)**: `StandardScaler` (with clipped `MinMaxScaler` variant for `MultinomialNB` non-negativity)
4. **Custom Escalation Risk Features (`EscalationRiskTransformer`)**:
   - `escalation_risk_score`: `(past_escalations + 1) * tier_weight * log1p(hours_since_reply)`
   - `sla_breach_flag`: Tier-aware SLA wait-time threshold breach indicator
   - `tier_risk_weight`: Numeric tier weight (`Free=1.0`, `Standard=1.5`, `Pro=2.2`, `Enterprise=3.0`)
   - `repeat_escalation_flag`: Indicator for `past_escalations >= 2`
   - `text_urgency_density`: Normalized urgency keyword density across subject and description

---

## Model Comparison

Four candidate algorithms are trained separately for **Priority** and **Routing Queue** on the 1,200-ticket training set and evaluated on the 300-ticket test set. The best model for each task is selected programmatically using **Macro F1** (with Accuracy tie-breaker).

### Priority Classification (300 Test Tickets)

| Algorithm | Accuracy | Macro F1 | Precision | Recall | Selected |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Multinomial Naive Bayes | 90.00% | 89.78% | 89.72% | 90.09% | |
| Random Forest | 89.67% | 89.30% | 88.45% | 90.48% | |
| Logistic Regression | 91.33% | 91.70% | 91.09% | 92.57% | |
| **Calibrated LinearSVC** | **92.00%** | **92.27%** | **91.69%** | **93.05%** | **Yes** |

### Routing Queue Classification (300 Test Tickets)

| Algorithm | Accuracy | Macro F1 | Precision | Recall | Selected |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Multinomial Naive Bayes** | **100.00%** | **100.00%** | **100.00%** | **100.00%** | **Yes** |
| Random Forest | 98.00% | 97.94% | 97.87% | 98.00% | |
| Logistic Regression | 100.00% | 100.00% | 100.00% | 100.00% | |
| Calibrated LinearSVC | 100.00% | 100.00% | 100.00% | 100.00% | |

---

## MLflow Experiment Tracking

Every training run is logged to MLflow experiment **`RouteGuard-Ticket-Triage`** (`mlruns/`):

- **Tracked Parameters**: `target`, `algorithm`, `dataset_hash` (SHA-256), `train_size`, `test_size`, `random_seed`, and all model hyperparameters (`hp_*`)
- **Tracked Metrics**: `accuracy`, `macro_f1`, `precision`, `recall`, `training_duration_sec`
- **Artifacts**: Confusion matrix JSON (`evaluation/*_confusion_matrix.json`) and serialized Scikit-learn pipelines (`model`)
- **Manifest**: Best artifacts are saved to `models/priority_model.joblib`, `models/queue_model.joblib`, and `models/model_manifest.json`

Launch MLflow UI locally:

```bash
mlflow ui --backend-store-uri ./mlruns --host 0.0.0.0 --port 5000
```

---

## FastAPI Endpoints

- `GET /health` — Backend, model readiness, MLflow connection status, app/model versions, uptime
- `GET /model-info` — Selected models, dataset metadata, confusion matrices, and 4-model comparison metrics
- `POST /predict` — Validates ticket payload with Pydantic, returns priority, recommended department, per-class confidence probabilities, model version, latency (ms), and unique `request_id`
- `GET /metrics` — Live aggregated statistics and recent inference events from `logs/inference.jsonl`
- `GET /experiments` — MLflow experiment runs, hyperparameters, metrics, and MLflow UI URL

Interactive Swagger UI is available at `http://localhost:8000/docs`.

---

## Monitoring

`src/monitoring.py` writes thread-safe structured JSON Lines to `logs/inference.jsonl`, capturing:
`request_id`, `timestamp`, `priority_prediction`, `recommended_department`, `confidence`, `model_version`, `inference_latency_ms`, `error`, and `input_metadata`.

`GET /metrics` aggregates total predictions, priority distribution, queue distribution, average latency, average confidence, and error count directly from `logs/inference.jsonl`.

---

## Docker

- `Dockerfile`: Uses `python:3.11-slim`, exposes port `8000`, pre-generates dataset and trains models, and ensures missing volume artifacts are bootstrapped at startup.
- `docker-compose.yml`: Orchestrates `backend` (`:8000`), `mlflow` (`:5000`), and `frontend` (`:5173`) with shared volumes for `./data`, `./models`, `./logs`, and `./mlruns`.
- `.dockerignore` and `.env.example` included.

Run with Docker Compose:

```bash
cp .env.example .env
docker compose up --build
```

---

## CI Pipeline

`.github/workflows/ci.yml` triggers on `push` and `pull_request` to `main`, `master`, and `develop`:
1. Sets up Python 3.11 and installs `requirements.txt`
2. Runs `flake8 src tests`
3. Generates dataset (`python -m src.data_generator`)
4. Trains models (`python -m src.train`)
5. Runs `pytest -v --tb=short`

---

## Testing

Pytest suite in `tests/`:
- `tests/test_data_generator.py`: Exact 1,500-row generation, seed 42 reproducibility, schema/domain validation
- `tests/test_features.py`: Custom escalation risk features and non-negative preprocessing for `MultinomialNB`
- `tests/test_training.py`: 1,200/300 split, 4-model training, MLflow logging, manifest generation, prediction probabilities
- `tests/test_api.py`: `/health`, `/model-info`, `/predict`, `/metrics`, `/experiments`, invalid input `422` handling, JSONL logging

Run tests locally:

```bash
pytest -v --tb=short
```

---

## Installation & Execution

### 1. Backend & ML Setup

```bash
python -m venv .venv
# Windows: .\.venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

python -m src.data_generator
python -m src.train
```

### 2. Frontend Setup

```bash
cd frontend
npm install
cd ..
```

### 3. Launch All Services

**Linux/macOS (`run.sh`):**
```bash
chmod +x run.sh
./run.sh
```

**Windows PowerShell (`launch.ps1`):**
```powershell
.\launch.ps1
```

**Service URLs:**
- Frontend Dashboard: `http://localhost:5173`
- FastAPI Backend: `http://localhost:8000`
- Swagger API Docs: `http://localhost:8000/docs`
- MLflow UI: `http://localhost:5000`
