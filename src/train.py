"""Model training, evaluation, selection, and MLflow tracking for RouteGuard."""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import mlflow
import mlflow.sklearn
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from src.config import (
    APP_VERSION,
    DATASET_PATH,
    EXPERIMENT_NAME,
    MANIFEST_PATH,
    MLFLOW_DIR,
    MLFLOW_TRACKING_URI,
    MODELS_DIR,
    PRIORITIES,
    PRIORITY_MODEL_PATH,
    QUEUE_MODEL_PATH,
    RANDOM_SEED,
    ROUTING_QUEUES,
    TEST_SIZE,
    TRAIN_SIZE,
)
from src.data_generator import compute_dataset_hash, save_dataset, validate_dataset
from src.features import INPUT_FEATURE_COLUMNS, build_preprocessor


def _build_candidate_models() -> List[Dict[str, Any]]:
    """Return the four classification candidate specifications."""
    return [
        {
            "name": "Multinomial Naive Bayes",
            "non_negative": True,
            "hyperparameters": {"alpha": 0.5, "fit_prior": True},
            "factory": lambda: MultinomialNB(alpha=0.5, fit_prior=True),
        },
        {
            "name": "Random Forest",
            "non_negative": False,
            "hyperparameters": {
                "n_estimators": 200,
                "max_depth": 24,
                "min_samples_split": 2,
                "random_state": RANDOM_SEED,
            },
            "factory": lambda: RandomForestClassifier(
                n_estimators=200,
                max_depth=24,
                min_samples_split=2,
                random_state=RANDOM_SEED,
                n_jobs=-1,
            ),
        },
        {
            "name": "Logistic Regression",
            "non_negative": False,
            "hyperparameters": {
                "C": 2.0,
                "max_iter": 1000,
                "solver": "lbfgs",
                "random_state": RANDOM_SEED,
            },
            "factory": lambda: LogisticRegression(
                C=2.0,
                max_iter=1000,
                solver="lbfgs",
                random_state=RANDOM_SEED,
            ),
        },
        {
            "name": "Calibrated LinearSVC",
            "non_negative": False,
            "hyperparameters": {
                "C": 1.0,
                "calibration_method": "sigmoid",
                "cv": 3,
                "random_state": RANDOM_SEED,
            },
            "factory": lambda: CalibratedClassifierCV(
                estimator=LinearSVC(C=1.0, random_state=RANDOM_SEED, dual="auto"),
                cv=3,
                method="sigmoid",
            ),
        },
    ]


def _load_or_create_dataset(dataset_path: Path = DATASET_PATH) -> pd.DataFrame:
    """Load dataset if present and valid; otherwise generate it."""
    if not dataset_path.exists():
        save_dataset(output_path=dataset_path)
    df = pd.read_csv(dataset_path)
    validate_dataset(df)
    return df


def _split_dataset(
    df: pd.DataFrame,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Split dataset into exact 1,200 training and 300 test records."""
    joint_strata = df["priority"].astype(str) + "_" + df["routing_queue"].astype(str)
    stratify_col = joint_strata if joint_strata.value_counts().min() >= 2 else df["priority"]
    train_df, test_df = train_test_split(
        df,
        train_size=TRAIN_SIZE,
        test_size=TEST_SIZE,
        random_state=RANDOM_SEED,
        stratify=stratify_col,
    )
    return train_df.reset_index(drop=True), test_df.reset_index(drop=True)


def _evaluate_predictions(
    y_true: pd.Series,
    y_pred: Any,
    labels: List[str],
) -> Tuple[Dict[str, float], List[List[int]]]:
    """Compute Accuracy, Macro F1, Precision, Recall, and Confusion Matrix."""
    metrics = {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "precision": round(float(precision_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, average="macro", zero_division=0)), 4),
    }
    cm = confusion_matrix(y_true, y_pred, labels=labels).tolist()
    return metrics, cm


def _train_target_models(
    target_col: str,
    labels: List[str],
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    dataset_hash: str,
    experiment_id: str,
    artifact_scratch_dir: Path,
) -> Tuple[Dict[str, Any], Pipeline]:
    """Train all 4 candidate models for a single target and select the winner."""
    X_train = train_df[INPUT_FEATURE_COLUMNS]
    y_train = train_df[target_col]
    X_test = test_df[INPUT_FEATURE_COLUMNS]
    y_test = test_df[target_col]

    candidates_summary: List[Dict[str, Any]] = []
    trained_pipelines: Dict[str, Pipeline] = {}

    for spec in _build_candidate_models():
        algo_name = spec["name"]
        hyperparams = spec["hyperparameters"]
        preprocessor = build_preprocessor(non_negative=spec["non_negative"])
        classifier = spec["factory"]()

        pipeline = Pipeline(
            steps=[
                ("preprocessor", preprocessor),
                ("classifier", classifier),
            ]
        )

        run_name = f"{target_col}__{algo_name.lower().replace(' ', '_')}"
        with mlflow.start_run(experiment_id=experiment_id, run_name=run_name) as run:
            start_time = time.perf_counter()
            pipeline.fit(X_train, y_train)
            duration_sec = round(time.perf_counter() - start_time, 4)

            y_pred = pipeline.predict(X_test)
            metrics, cm = _evaluate_predictions(y_test, y_pred, labels=labels)

            mlflow.log_param("target", target_col)
            mlflow.log_param("algorithm", algo_name)
            mlflow.log_param("dataset_hash", dataset_hash)
            mlflow.log_param("train_size", len(train_df))
            mlflow.log_param("test_size", len(test_df))
            mlflow.log_param("random_seed", RANDOM_SEED)
            for param_key, param_val in hyperparams.items():
                mlflow.log_param(f"hp_{param_key}", param_val)

            mlflow.log_metric("accuracy", metrics["accuracy"])
            mlflow.log_metric("macro_f1", metrics["macro_f1"])
            mlflow.log_metric("precision", metrics["precision"])
            mlflow.log_metric("recall", metrics["recall"])
            mlflow.log_metric("training_duration_sec", duration_sec)

            cm_payload = {"labels": labels, "matrix": cm}
            cm_file = artifact_scratch_dir / f"{run_name}_confusion_matrix.json"
            cm_file.write_text(json.dumps(cm_payload, indent=2), encoding="utf-8")
            mlflow.log_artifact(str(cm_file), artifact_path="evaluation")

            mlflow.sklearn.log_model(pipeline, artifact_path="model")

            candidate_record = {
                "algorithm": algo_name,
                "mlflow_run_id": run.info.run_id,
                "hyperparameters": hyperparams,
                "training_duration_sec": duration_sec,
                "metrics": metrics,
                "confusion_matrix": cm_payload,
                "selected": False,
            }
            candidates_summary.append(candidate_record)
            trained_pipelines[algo_name] = pipeline

    # Select best model strictly from actual test evaluation results
    best_candidate = max(
        candidates_summary,
        key=lambda item: (item["metrics"]["macro_f1"], item["metrics"]["accuracy"]),
    )
    best_candidate["selected"] = True
    best_pipeline = trained_pipelines[best_candidate["algorithm"]]

    target_result = {
        "labels": labels,
        "selected_model": best_candidate,
        "candidates": candidates_summary,
    }
    return target_result, best_pipeline


def run_training_pipeline(
    dataset_path: Path = DATASET_PATH,
    models_dir: Path = MODELS_DIR,
    manifest_path: Path = MANIFEST_PATH,
    mlflow_tracking_uri: str = MLFLOW_TRACKING_URI,
) -> Dict[str, Any]:
    """Execute full training, evaluation, MLflow logging, and artifact export."""
    models_dir.mkdir(parents=True, exist_ok=True)
    MLFLOW_DIR.mkdir(parents=True, exist_ok=True)
    artifact_scratch = models_dir / "_eval_artifacts"
    artifact_scratch.mkdir(parents=True, exist_ok=True)

    df = _load_or_create_dataset(dataset_path=dataset_path)
    dataset_hash = compute_dataset_hash(dataset_path)
    train_df, test_df = _split_dataset(df)

    mlflow.set_tracking_uri(mlflow_tracking_uri)
    experiment = mlflow.get_experiment_by_name(EXPERIMENT_NAME)
    if experiment is None:
        experiment_id = mlflow.create_experiment(EXPERIMENT_NAME)
    else:
        experiment_id = experiment.experiment_id

    priority_summary, best_priority_pipeline = _train_target_models(
        target_col="priority",
        labels=PRIORITIES,
        train_df=train_df,
        test_df=test_df,
        dataset_hash=dataset_hash,
        experiment_id=experiment_id,
        artifact_scratch_dir=artifact_scratch,
    )

    queue_summary, best_queue_pipeline = _train_target_models(
        target_col="routing_queue",
        labels=ROUTING_QUEUES,
        train_df=train_df,
        test_df=test_df,
        dataset_hash=dataset_hash,
        experiment_id=experiment_id,
        artifact_scratch_dir=artifact_scratch,
    )

    priority_out = models_dir / PRIORITY_MODEL_PATH.name
    queue_out = models_dir / QUEUE_MODEL_PATH.name
    joblib.dump(best_priority_pipeline, priority_out)
    joblib.dump(best_queue_pipeline, queue_out)

    trained_at = datetime.now(timezone.utc).isoformat()
    model_version = f"rg-{APP_VERSION}-{dataset_hash[:8]}"

    manifest = {
        "model_version": model_version,
        "app_version": APP_VERSION,
        "trained_at": trained_at,
        "experiment_name": EXPERIMENT_NAME,
        "experiment_id": experiment_id,
        "mlflow_tracking_uri": mlflow_tracking_uri,
        "dataset": {
            "path": str(dataset_path),
            "total_rows": int(len(df)),
            "train_rows": int(len(train_df)),
            "test_rows": int(len(test_df)),
            "random_seed": RANDOM_SEED,
            "sha256": dataset_hash,
        },
        "artifacts": {
            "priority_model": str(priority_out),
            "queue_model": str(queue_out),
        },
        "targets": {
            "priority": priority_summary,
            "routing_queue": queue_summary,
        },
    }

    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    result = run_training_pipeline()
    print(f"Training complete. Model version: {result['model_version']}")
    for target_name, info in result["targets"].items():
        winner = info["selected_model"]
        print(
            f"Best {target_name}: {winner['algorithm']} "
            f"(Accuracy={winner['metrics']['accuracy']}, MacroF1={winner['metrics']['macro_f1']})"
        )
