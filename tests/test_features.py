"""Tests for feature engineering and preprocessing transformers."""

import numpy as np
import pandas as pd

from src.data_generator import generate_tickets
from src.features import EscalationRiskTransformer, INPUT_FEATURE_COLUMNS, build_preprocessor


def test_escalation_risk_transformer_outputs_expected_features():
    df = pd.DataFrame(
        [
            {
                "subject": "[URGENT] System outage",
                "description": "Critical failure blocking production immediately",
                "customer_tier": "Enterprise",
                "channel": "API",
                "past_escalations": 3,
                "hours_since_reply": 10.0,
            },
            {
                "subject": "Documentation question",
                "description": "Looking for general guide on exports",
                "customer_tier": "Free",
                "channel": "Portal",
                "past_escalations": 0,
                "hours_since_reply": 1.0,
            },
        ]
    )
    transformer = EscalationRiskTransformer()
    output = transformer.fit_transform(df)
    assert output.shape == (2, 5)
    assert np.isfinite(output).all()
    # Enterprise urgent ticket should have higher escalation risk score & SLA breach flag
    assert output[0, 0] > output[1, 0]
    assert output[0, 1] == 1.0
    assert output[1, 1] == 0.0


def test_preprocessor_standard_and_non_negative_modes():
    df = generate_tickets(n_samples=150, seed=42)
    X = df[INPUT_FEATURE_COLUMNS]

    standard_prep = build_preprocessor(non_negative=False)
    X_std = standard_prep.fit_transform(X)
    assert X_std.shape[0] == 150
    assert X_std.shape[1] > 10

    nb_prep = build_preprocessor(non_negative=True)
    X_nb = nb_prep.fit_transform(X.iloc[:100])
    assert X_nb.min() >= 0.0

    # Extreme out-of-range test values should still remain non-negative due to clipping
    extreme_df = pd.DataFrame(
        [
            {
                "subject": "Extreme low",
                "description": "Zero wait test",
                "customer_tier": "Free",
                "channel": "Email",
                "past_escalations": 0,
                "hours_since_reply": 0.0,
            },
            {
                "subject": "Extreme high",
                "description": "Urgent critical outage down blocked",
                "customer_tier": "Enterprise",
                "channel": "Phone",
                "past_escalations": 50,
                "hours_since_reply": 500.0,
            },
        ]
    )
    X_extreme = nb_prep.transform(extreme_df)
    assert X_extreme.min() >= 0.0
