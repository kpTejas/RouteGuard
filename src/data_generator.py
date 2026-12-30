"""Synthetic helpdesk ticket dataset generator and validator for RouteGuard."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Tuple

import numpy as np
import pandas as pd

from src.config import (
    CHANNELS,
    CUSTOMER_TIERS,
    DATA_DIR,
    DATASET_PATH,
    DATASET_SIZE,
    PRIORITIES,
    RANDOM_SEED,
    ROUTING_QUEUES,
)

QUEUE_TEMPLATES = {
    "Technical": {
        "subjects": [
            "API returning 502 Bad Gateway on {service}",
            "Webhook delivery failing with timeout error",
            "SDK crash when parsing {feature} payload",
            "Database sync latency spike in {region}",
            "SSL handshake error on custom domain endpoint",
            "Production service outage affecting {service}",
            "Intermittent 500 Internal Server Error on export",
            "Docker agent failing health checks after upgrade",
            "GraphQL query timeout on analytics endpoint",
            "Authentication token verification throwing exception",
        ],
        "descriptions": [
            (
                "Our integration with {service} started failing {timing} with HTTP {code} "
                "errors. Logs show connection resets and {impact}. {urgency_note}"
            ),
            (
                "After deploying v{ver}, the {feature} pipeline crashes during batch "
                "processing. Stack trace points to worker timeout in {region}. {urgency_note}"
            ),
            (
                "Monitoring alerts indicate elevated error rates on the REST API and "
                "webhook retries are exhausting queues. {impact}. {urgency_note}"
            ),
            (
                "Engineers cannot connect to the staging or production {service} cluster "
                "since {timing}. Requesting root cause investigation. {urgency_note}"
            ),
        ],
    },
    "Billing": {
        "subjects": [
            "Duplicate charge on invoice #{inv}",
            "Unable to update corporate credit card for renewal",
            "Overcharge discrepancy on monthly seat billing",
            "Requesting VAT tax exemption on annual invoice",
            "Payment failed and account marked past due",
            "Need itemized receipt for enterprise subscription",
            "Prorated refund missing after plan downgrade",
            "PO number missing from automated billing statement",
            "Subscription renewal blocked by payment gateway error",
            "Usage overage calculation looks incorrect on {month} bill",
        ],
        "descriptions": [
            (
                "Our finance team noticed an unexpected charge of ${amount} on invoice "
                "#{inv} for {month}. Please review seat count and issue credit if "
                "applicable. {urgency_note}"
            ),
            (
                "Automatic card billing failed during renewal for our {tier} plan and "
                "the billing portal shows a payment lock. {impact}. {urgency_note}"
            ),
            (
                "We downgraded {seats} licenses last week, yet the current statement "
                "reflects full pricing without proration. {urgency_note}"
            ),
            (
                "Procurement requires an updated PDF invoice with tax ID and PO "
                "reference before releasing wire transfer payment. {urgency_note}"
            ),
        ],
    },
    "Account": {
        "subjects": [
            "SSO SAML login loop locking out team members",
            "Admin MFA device lost and recovery needed",
            "Cannot transfer organization ownership to new lead",
            "Role-based access permissions not applying to new users",
            "Security audit requires immediate session revocation",
            "Account suspended unexpectedly after domain verification",
            "SCIM user provisioning failing to deactivate leavers",
            "Need to merge two workspace accounts under one org",
            "Password reset emails not arriving for {domain}",
            "Compliance team requesting SOC2 access log export",
        ],
        "descriptions": [
            (
                "Users authenticating through Okta SAML SSO are redirected in a loop "
                "and locked out of their workspace. {impact}. {urgency_note}"
            ),
            (
                "Our primary organization admin left the company and we need ownership "
                "transferred plus MFA reset for security continuity. {urgency_note}"
            ),
            (
                "SCIM directory sync stopped updating group roles, leaving contractors "
                "with elevated admin permissions. {urgency_note}"
            ),
            (
                "Multiple employees on {domain} cannot sign in because verification "
                "codes are rejected or delayed. {urgency_note}"
            ),
        ],
    },
    "General": {
        "subjects": [
            "Question about upcoming roadmap for {feature}",
            "How to configure custom notification digests",
            "Requesting onboarding training session for new team",
            "Clarification on data retention policy documentation",
            "Feedback on dashboard export formatting options",
            "Where to find changelog notes for recent release",
            "Guidance on best practices for workspace tagging",
            "Inquiry about sandbox environment availability",
            "Feature request for scheduled weekly PDF reports",
            "General question regarding API rate limit tiers",
        ],
        "descriptions": [
            (
                "Could you point us to documentation explaining how {feature} works "
                "for distributed teams? No outage, just planning rollout. {urgency_note}"
            ),
            (
                "We are onboarding {seats} new team members next month and would like "
                "recommended setup guides and training resources. {urgency_note}"
            ),
            (
                "Our product manager asked whether scheduled report exports or custom "
                "templates are planned in the Q3 roadmap. {urgency_note}"
            ),
            (
                "Looking for general guidance on archiving inactive projects without "
                "affecting historical search metrics. {urgency_note}"
            ),
        ],
    },
}

URGENCY_NOTES = {
    "Critical": [
        "Complete production outage blocking all customer operations immediately.",
        "Urgent critical failure causing severe business disruption and SLA breach.",
        "Entire team is blocked and system is down; immediate escalation required.",
        "Security or payment failure halting live production traffic right now.",
    ],
    "High": [
        "Major workflow is broken for multiple users and needs prompt attention.",
        "High impact issue delaying critical daily deliverables.",
        "Repeated failures affecting key client accounts; awaiting urgent fix.",
        "Significant degradation reported across primary team operations.",
    ],
    "Medium": [
        "Workaround exists temporarily, though issue impacts normal efficiency.",
        "Moderate inconvenience for one department; please investigate soon.",
        "Partial functionality affected during non-peak hours.",
        "Standard support request affecting secondary workflow.",
    ],
    "Low": [
        "Informational inquiry with no impact on live operations.",
        "Low priority enhancement question whenever your team has time.",
        "No urgency; simply seeking clarification for future planning.",
        "Minor cosmetic question during routine workspace review.",
    ],
}

SERVICES = ["ingest-api", "auth-gateway", "billing-sync", "analytics-worker", "search-index"]
FEATURES = ["audit-log", "bulk-import", "sso-bridge", "webhook-router", "custom-reports"]
REGIONS = ["us-east-1", "eu-west-1", "ap-south-1", "us-west-2"]
IMPACTS = [
    "all downstream jobs are stalled",
    "customers are seeing intermittent failures",
    "automated alerts have been firing continuously",
    "only partial records are being processed",
    "internal workflows remain operational with manual steps",
]
TIMINGS = ["2 hours ago", "this morning", "right after maintenance", "yesterday evening"]
MONTHS = ["October", "November", "December", "January"]
DOMAINS = ["acme-corp.io", "northstar.dev", "vertexhealth.com", "finbridge.co"]


def _determine_priority(
    rng: np.random.Generator,
    queue: str,
    tier: str,
    channel: str,
    past_escalations: int,
    hours_since_reply: float,
) -> Tuple[str, str]:
    """Compute realistic priority label and matching severity cue."""
    score = 0.0

    # Queue baseline severity
    queue_weights = {
        "Technical": 1.35,
        "Account": 1.15,
        "Billing": 0.90,
        "General": 0.15,
    }
    score += queue_weights[queue]

    # Customer tier impact
    tier_weights = {
        "Free": 0.15,
        "Standard": 0.65,
        "Pro": 1.25,
        "Enterprise": 1.95,
    }
    score += tier_weights[tier]

    # Escalation history & response wait time
    score += min(past_escalations, 5) * 0.65
    if hours_since_reply > 48:
        score += 1.45
    elif hours_since_reply > 24:
        score += 0.95
    elif hours_since_reply > 8:
        score += 0.45

    if channel in ("Phone", "API"):
        score += 0.35

    # Controlled stochasticity so boundaries remain realistic
    score += float(rng.normal(0.0, 0.55))

    if score >= 4.45:
        priority = "Critical"
    elif score >= 3.05:
        priority = "High"
    elif score >= 1.75:
        priority = "Medium"
    else:
        priority = "Low"

    # Match urgency note mostly to priority with slight realistic ambiguity
    if rng.random() < 0.88:
        note_level = priority
    else:
        note_level = str(rng.choice(PRIORITIES))

    urgency_note = str(rng.choice(URGENCY_NOTES[note_level]))
    return priority, urgency_note


def generate_tickets(
    n_samples: int = DATASET_SIZE,
    seed: int = RANDOM_SEED,
) -> pd.DataFrame:
    """Generate a reproducible synthetic helpdesk ticket dataset."""
    rng = np.random.default_rng(seed)

    tier_probs = [0.22, 0.33, 0.27, 0.18]
    channel_probs = [0.34, 0.24, 0.14, 0.18, 0.10]
    queue_probs = [0.34, 0.24, 0.22, 0.20]

    records = []
    for idx in range(1, n_samples + 1):
        queue = str(rng.choice(ROUTING_QUEUES, p=queue_probs))
        tier = str(rng.choice(CUSTOMER_TIERS, p=tier_probs))
        channel = str(rng.choice(CHANNELS, p=channel_probs))

        # Past escalations correlated with tier and queue
        lam_esc = 0.6 + (0.6 if tier in ("Pro", "Enterprise") else 0.1) + (0.4 if queue == "Technical" else 0.0)
        past_escalations = int(min(rng.poisson(lam_esc), 6))

        # Hours since reply skewed positively with occasional SLA breaches
        hours_since_reply = float(np.round(min(rng.exponential(scale=16.0) + 0.5, 120.0), 1))

        priority, urgency_note = _determine_priority(
            rng=rng,
            queue=queue,
            tier=tier,
            channel=channel,
            past_escalations=past_escalations,
            hours_since_reply=hours_since_reply,
        )

        # Prefix critical/high subjects occasionally with realistic tags
        subj_tpl = str(rng.choice(QUEUE_TEMPLATES[queue]["subjects"]))
        desc_tpl = str(rng.choice(QUEUE_TEMPLATES[queue]["descriptions"]))

        ctx = {
            "service": str(rng.choice(SERVICES)),
            "feature": str(rng.choice(FEATURES)),
            "region": str(rng.choice(REGIONS)),
            "impact": str(rng.choice(IMPACTS)),
            "timing": str(rng.choice(TIMINGS)),
            "code": int(rng.choice([500, 502, 503, 504, 429])),
            "ver": f"{int(rng.integers(2, 5))}.{int(rng.integers(0, 9))}.{int(rng.integers(0, 12))}",
            "inv": int(rng.integers(10400, 99800)),
            "amount": int(rng.integers(120, 4800)),
            "month": str(rng.choice(MONTHS)),
            "tier": tier,
            "seats": int(rng.integers(5, 120)),
            "domain": str(rng.choice(DOMAINS)),
            "urgency_note": urgency_note,
        }

        subject = subj_tpl.format(**ctx)
        if priority == "Critical" and rng.random() < 0.55:
            subject = f"[URGENT] {subject}"
        elif priority == "High" and rng.random() < 0.30:
            subject = f"[Escalated] {subject}"

        description = desc_tpl.format(**ctx)

        # Introduce realistic cross-functional phrasing on ~6% of tickets
        if rng.random() < 0.06:
            cross_cue_queue = str(rng.choice([q for q in ROUTING_QUEUES if q != queue]))
            cross_subj = str(rng.choice(QUEUE_TEMPLATES[cross_cue_queue]["subjects"])).format(**ctx)
            subject = f"{subject} ({cross_subj.split(' ')[0]} follow-up)"
            description = (
                f"{description} Also cross-referencing earlier inquiry: "
                f"{str(rng.choice(QUEUE_TEMPLATES[cross_cue_queue]['descriptions'])).format(**ctx)}"
            )

        records.append(
            {
                "ticket_id": f"RG-{10000 + idx}",
                "subject": subject,
                "description": description,
                "customer_tier": tier,
                "channel": channel,
                "past_escalations": past_escalations,
                "hours_since_reply": hours_since_reply,
                "priority": priority,
                "routing_queue": queue,
            }
        )

    df = pd.DataFrame(records)
    validate_dataset(df, expected_rows=n_samples)
    return df


def validate_dataset(df: pd.DataFrame, expected_rows: int = DATASET_SIZE) -> None:
    """Validate dataset schema, completeness, and label domains."""
    required_columns = [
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
    missing_cols = [col for col in required_columns if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Dataset missing required columns: {missing_cols}")

    if len(df) != expected_rows:
        raise ValueError(f"Expected {expected_rows} rows, got {len(df)}")

    if df[required_columns].isna().any().any():
        raise ValueError("Dataset contains null values")

    if df["ticket_id"].nunique() != len(df):
        raise ValueError("ticket_id values must be unique")

    if not set(df["customer_tier"]).issubset(set(CUSTOMER_TIERS)):
        raise ValueError("Invalid customer_tier values found")

    if not set(df["channel"]).issubset(set(CHANNELS)):
        raise ValueError("Invalid channel values found")

    if not set(df["priority"]).issubset(set(PRIORITIES)):
        raise ValueError("Invalid priority labels found")

    if not set(df["routing_queue"]).issubset(set(ROUTING_QUEUES)):
        raise ValueError("Invalid routing_queue labels found")

    if (df["past_escalations"] < 0).any() or (df["hours_since_reply"] < 0).any():
        raise ValueError("Numeric wait/escalation columns cannot be negative")


def compute_dataset_hash(path: Path = DATASET_PATH) -> str:
    """Return SHA-256 hex digest of the dataset CSV."""
    sha256 = hashlib.sha256()
    with open(path, "rb") as file_obj:
        for chunk in iter(lambda: file_obj.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def save_dataset(
    output_path: Path = DATASET_PATH,
    n_samples: int = DATASET_SIZE,
    seed: int = RANDOM_SEED,
) -> Path:
    """Generate and persist the synthetic dataset to CSV."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df = generate_tickets(n_samples=n_samples, seed=seed)
    df.to_csv(output_path, index=False)
    return output_path


if __name__ == "__main__":
    saved_path = save_dataset()
    digest = compute_dataset_hash(saved_path)
    df_saved = pd.read_csv(saved_path)
    print(f"Generated {len(df_saved)} tickets at {saved_path}")
    print(f"SHA-256: {digest}")
    print("Priority counts:", df_saved["priority"].value_counts().to_dict())
    print("Queue counts:", df_saved["routing_queue"].value_counts().to_dict())
