"""Feature engineering and preprocessing pipelines for RouteGuard."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder, StandardScaler

from src.config import CHANNELS, CUSTOMER_TIERS, TIER_RISK_MAP

URGENCY_KEYWORDS = (
    "urgent",
    "critical",
    "outage",
    "down",
    "blocked",
    "broken",
    "immediately",
    "failure",
    "breach",
    "escalated",
    "halting",
    "locked",
)

INPUT_FEATURE_COLUMNS = [
    "subject",
    "description",
    "customer_tier",
    "channel",
    "past_escalations",
    "hours_since_reply",
]


class CombinedTextExtractor(BaseEstimator, TransformerMixin):
    """Combine ticket subject and description into a single text sequence."""

    def fit(self, X: pd.DataFrame, y=None):  # noqa: N803
        return self

    def transform(self, X: pd.DataFrame) -> np.ndarray:  # noqa: N803
        df = X if isinstance(X, pd.DataFrame) else pd.DataFrame(X, columns=["subject", "description"])
        subjects = df["subject"].fillna("").astype(str).str.strip()
        descriptions = df["description"].fillna("").astype(str).str.strip()
        combined = (subjects + " " + descriptions).str.strip()
        return combined.to_numpy()


class EscalationRiskTransformer(BaseEstimator, TransformerMixin):
    """Compute domain-specific escalation risk and SLA breach features."""

    def fit(self, X: pd.DataFrame, y=None):  # noqa: N803
        return self

    def transform(self, X: pd.DataFrame) -> np.ndarray:  # noqa: N803
        df = X if isinstance(X, pd.DataFrame) else pd.DataFrame(
            X,
            columns=[
                "customer_tier",
                "past_escalations",
                "hours_since_reply",
                "subject",
                "description",
            ],
        )

        tier_weights = (
            df["customer_tier"]
            .astype(str)
            .map(TIER_RISK_MAP)
            .fillna(1.0)
            .to_numpy(dtype=float)
        )
        escalations = pd.to_numeric(df["past_escalations"], errors="coerce").fillna(0.0).to_numpy(dtype=float)
        hours = pd.to_numeric(df["hours_since_reply"], errors="coerce").fillna(0.0).to_numpy(dtype=float)

        # Compound risk score combining escalations, SLA tier weight, and log wait time
        escalation_risk_score = (escalations + 1.0) * tier_weights * np.log1p(np.maximum(hours, 0.0))

        # Tier-aware SLA breach indicator
        tiers = df["customer_tier"].astype(str).to_numpy()
        sla_breach_flag = np.where(
            ((tiers == "Enterprise") & (hours > 4.0))
            | ((tiers == "Pro") & (hours > 12.0))
            | (hours > 36.0),
            1.0,
            0.0,
        )

        repeat_escalation_flag = np.where(escalations >= 2.0, 1.0, 0.0)

        combined_text = (
            df["subject"].fillna("").astype(str) + " " + df["description"].fillna("").astype(str)
        ).str.lower()

        urgency_hits = np.zeros(len(df), dtype=float)
        for idx, text in enumerate(combined_text):
            words = text.split()
            word_count = max(len(words), 1)
            hits = sum(1 for kw in URGENCY_KEYWORDS if kw in text)
            urgency_hits[idx] = hits / float(word_count)

        return np.column_stack(
            [
                escalation_risk_score,
                sla_breach_flag,
                tier_weights,
                repeat_escalation_flag,
                urgency_hits,
            ]
        )


def _build_numeric_scaler(non_negative: bool = False) -> Pipeline:
    """Create standard scaler pipeline, optionally clipped to [0, 1] for MultinomialNB."""
    if non_negative:
        return Pipeline(
            steps=[
                ("standard", StandardScaler()),
                ("minmax", MinMaxScaler(feature_range=(0.0, 1.0), clip=True)),
            ]
        )
    return Pipeline(steps=[("standard", StandardScaler())])


def build_preprocessor(non_negative: bool = False) -> ColumnTransformer:
    """Build ColumnTransformer combining TF-IDF, OHE, StandardScaler, and risk features."""
    text_pipeline = Pipeline(
        steps=[
            ("combine", CombinedTextExtractor()),
            (
                "tfidf",
                TfidfVectorizer(
                    max_features=1800,
                    ngram_range=(1, 2),
                    stop_words="english",
                    sublinear_tf=True,
                ),
            ),
        ]
    )

    categorical_pipeline = OneHotEncoder(
        categories=[CUSTOMER_TIERS, CHANNELS],
        handle_unknown="ignore",
    )

    numeric_pipeline = _build_numeric_scaler(non_negative=non_negative)

    risk_pipeline = Pipeline(
        steps=[
            ("risk_features", EscalationRiskTransformer()),
            ("scaler", _build_numeric_scaler(non_negative=non_negative)),
        ]
    )

    return ColumnTransformer(
        transformers=[
            ("text", text_pipeline, ["subject", "description"]),
            ("categorical", categorical_pipeline, ["customer_tier", "channel"]),
            ("numeric", numeric_pipeline, ["past_escalations", "hours_since_reply"]),
            (
                "escalation_risk",
                risk_pipeline,
                [
                    "customer_tier",
                    "past_escalations",
                    "hours_since_reply",
                    "subject",
                    "description",
                ],
            ),
        ],
        remainder="drop",
    )
