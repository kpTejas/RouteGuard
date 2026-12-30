"""Tests for synthetic dataset generation and validation."""

import pandas as pd
import pytest

from src.config import CHANNELS, CUSTOMER_TIERS, DATASET_SIZE, PRIORITIES, RANDOM_SEED, ROUTING_QUEUES
from src.data_generator import generate_tickets, validate_dataset


def test_dataset_exact_size_and_columns():
    df = generate_tickets(n_samples=DATASET_SIZE, seed=RANDOM_SEED)
    expected_cols = [
        "ticket_id",
        "subject",
        "description",
        "customer_tier",
        "channel",
        "past_escalations",
        "hours_since_reply",
        "priority",
        "routing_queue",
    ]
    assert len(df) == 1500
    assert list(df.columns) == expected_cols
    assert df["ticket_id"].nunique() == 1500


def test_dataset_reproducibility_seed_42():
    df_a = generate_tickets(n_samples=DATASET_SIZE, seed=42)
    df_b = generate_tickets(n_samples=DATASET_SIZE, seed=42)
    pd.testing.assert_frame_equal(df_a, df_b)


def test_dataset_valid_domains():
    df = generate_tickets(n_samples=DATASET_SIZE, seed=RANDOM_SEED)
    assert set(df["customer_tier"]).issubset(set(CUSTOMER_TIERS))
    assert set(df["channel"]).issubset(set(CHANNELS))
    assert set(df["priority"]) == set(PRIORITIES)
    assert set(df["routing_queue"]) == set(ROUTING_QUEUES)
    assert (df["past_escalations"] >= 0).all()
    assert (df["hours_since_reply"] >= 0).all()


def test_dataset_validation_rejects_corrupted_data():
    df = generate_tickets(n_samples=DATASET_SIZE, seed=RANDOM_SEED)
    bad_df = df.iloc[:100].copy()
    with pytest.raises(ValueError, match="Expected 1500 rows"):
        validate_dataset(bad_df, expected_rows=1500)

    bad_label_df = df.copy()
    bad_label_df.loc[0, "priority"] = "UnknownPriority"
    with pytest.raises(ValueError, match="Invalid priority"):
        validate_dataset(bad_label_df)
