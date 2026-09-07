"""Generate the synthetic product-analytics datasets used by this project.

IMPORTANT: every row produced here is SYNTHETIC. It does not represent
real users, real transactions, or any real company's data. It exists so
the funnel, experimentation and business-analytics modules have a
plausible fintech-shaped dataset to run against, in the spirit of a
consumer-finance sign-up flow (loosely: signup -> verification ->
card activation -> first transaction -> retention).

Running this script with the fixed RANDOM_SEED always produces byte-identical
output, which is what makes the rest of the pipeline reproducible.
"""
from __future__ import annotations

import sys
from pathlib import Path

if __name__ == "__main__":
    # Allow `python scripts/generate_synthetic_data.py` as well as
    # `python -m scripts.generate_synthetic_data` -- both are documented.
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd

from src.config import (
    DATA_SYNTHETIC_DIR,
    EXPERIMENT_CSV,
    FUNNEL_EVENTS_CSV,
    RANDOM_SEED,
    TRANSACTIONS_CSV,
    USERS_CSV,
)

N_USERS = 5000
COUNTRIES = ["UK", "Poland", "Spain", "Portugal", "UAE"]
COUNTRY_WEIGHTS = [0.35, 0.25, 0.15, 0.15, 0.10]
CHANNELS = ["organic", "paid_social", "referral", "app_store", "partnership"]
CHANNEL_WEIGHTS = [0.30, 0.25, 0.20, 0.15, 0.10]
DEVICES = ["iOS", "Android", "Web"]
DEVICE_WEIGHTS = [0.45, 0.45, 0.10]
SEGMENTS = ["mass_market", "young_professional", "student", "premium_prospect"]
SEGMENT_WEIGHTS = [0.40, 0.30, 0.20, 0.10]

START_DATE = pd.Timestamp("2026-01-01")
END_DATE = pd.Timestamp("2026-06-30")


def _random_dates(rng: np.random.Generator, n: int) -> pd.Series:
    span_days = (END_DATE - START_DATE).days
    offsets = rng.integers(0, span_days, size=n)
    return START_DATE + pd.to_timedelta(offsets, unit="D")


def generate_users(rng: np.random.Generator) -> pd.DataFrame:
    user_ids = np.arange(1, N_USERS + 1)
    country = rng.choice(COUNTRIES, size=N_USERS, p=COUNTRY_WEIGHTS)
    channel = rng.choice(CHANNELS, size=N_USERS, p=CHANNEL_WEIGHTS)
    device = rng.choice(DEVICES, size=N_USERS, p=DEVICE_WEIGHTS)
    segment = rng.choice(SEGMENTS, size=N_USERS, p=SEGMENT_WEIGHTS)
    signup_date = _random_dates(rng, N_USERS)

    # A/B test: simplified onboarding (treatment) vs existing onboarding
    # (control), 50/50 assignment, independent of the other attributes.
    variant = rng.choice(["control", "treatment"], size=N_USERS, p=[0.5, 0.5])

    return pd.DataFrame(
        {
            "user_id": user_ids,
            "signup_date": signup_date.strftime("%Y-%m-%d"),
            "country": country,
            "acquisition_channel": channel,
            "device": device,
            "segment": segment,
            "experiment_variant": variant,
        }
    )


def _stage_probability(base_p: float, variant: np.ndarray, treatment_lift: float) -> np.ndarray:
    """Treatment gets an absolute lift on top of the base probability,
    clipped to a valid probability range."""
    p = np.where(variant == "treatment", base_p + treatment_lift, base_p)
    return np.clip(p, 0.0, 1.0)


def generate_funnel_events(users: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Simulate each user's progress through:
    signup -> verification -> activation -> first_transaction -> retained (day 30)

    Stage probabilities vary by segment and acquisition channel (so the
    funnel breakdown-by-dimension analysis has real signal to find), and
    the treatment arm of the onboarding experiment gets a deliberate,
    modest lift at the verification and activation stages -- the two
    stages a "simplified onboarding" redesign would plausibly affect.
    """
    n = len(users)
    variant = users["experiment_variant"].to_numpy()
    segment = users["segment"].to_numpy()
    channel = users["acquisition_channel"].to_numpy()

    segment_boost = {
        "premium_prospect": 0.10,
        "young_professional": 0.05,
        "mass_market": 0.0,
        "student": -0.05,
    }
    channel_boost = {
        "referral": 0.08,
        "organic": 0.04,
        "app_store": 0.0,
        "partnership": 0.0,
        "paid_social": -0.06,
    }
    seg_adj = np.array([segment_boost[s] for s in segment])
    chan_adj = np.array([channel_boost[c] for c in channel])

    everyone_signed_up = np.ones(n, dtype=bool)

    p_verify = np.clip(0.68 + seg_adj + chan_adj, 0.05, 0.98)
    p_verify = _stage_probability(p_verify, variant, treatment_lift=0.06)
    verified = rng.random(n) < p_verify

    p_activate = np.clip(0.75 + seg_adj * 0.6 + chan_adj * 0.6, 0.05, 0.98)
    p_activate = _stage_probability(p_activate, variant, treatment_lift=0.04)
    activated = verified & (rng.random(n) < p_activate)

    p_first_txn = np.clip(0.70 + seg_adj * 0.4, 0.05, 0.98)
    first_txn = activated & (rng.random(n) < p_first_txn)

    p_retained = np.clip(0.55 + seg_adj * 0.5, 0.05, 0.95)
    retained = first_txn & (rng.random(n) < p_retained)

    events = []
    stage_flags = [
        ("signup", everyone_signed_up, 0),
        ("verification", verified, 1),
        ("activation", activated, 3),
        ("first_transaction", first_txn, 5),
        ("retained_day30", retained, 30),
    ]
    signup_dates = pd.to_datetime(users["signup_date"])
    for stage_name, mask, day_offset in stage_flags:
        idx = np.where(mask)[0]
        stage_dates = signup_dates.iloc[idx] + pd.to_timedelta(day_offset, unit="D")
        events.append(
            pd.DataFrame(
                {
                    "user_id": users["user_id"].iloc[idx].to_numpy(),
                    "stage": stage_name,
                    "event_date": stage_dates.dt.strftime("%Y-%m-%d").to_numpy(),
                }
            )
        )
    return pd.concat(events, ignore_index=True)


def generate_transactions(users: pd.DataFrame, funnel_events: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """One synthetic first-transaction row per user who reached that stage,
    with an amount, an interchange-style revenue take, and an acquisition
    incentive cost -- enough to compute simple unit economics."""
    txn_users = funnel_events.loc[funnel_events["stage"] == "first_transaction", ["user_id", "event_date"]]
    merged = txn_users.merge(users[["user_id", "segment", "acquisition_channel", "country"]], on="user_id")

    segment_txn_mean = {
        "premium_prospect": 220.0,
        "young_professional": 95.0,
        "mass_market": 60.0,
        "student": 30.0,
    }
    means = merged["segment"].map(segment_txn_mean).to_numpy()
    amounts = rng.lognormal(mean=np.log(means), sigma=0.5)
    amounts = np.round(amounts, 2)

    take_rate = 0.012  # 1.2% interchange-style revenue take, illustrative only
    revenue = np.round(amounts * take_rate, 4)

    incentive_cost = {
        "referral": 8.0,
        "paid_social": 12.0,
        "organic": 1.0,
        "app_store": 0.0,
        "partnership": 6.0,
    }
    cac_incentive = merged["acquisition_channel"].map(incentive_cost).to_numpy()

    merged["transaction_amount"] = amounts
    merged["revenue"] = revenue
    merged["acquisition_incentive_cost"] = cac_incentive
    return merged.rename(columns={"event_date": "transaction_date"})


def main() -> None:
    DATA_SYNTHETIC_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(RANDOM_SEED)

    users = generate_users(rng)
    funnel_events = generate_funnel_events(users, rng)
    transactions = generate_transactions(users, funnel_events, rng)

    users.to_csv(USERS_CSV, index=False)
    funnel_events.to_csv(FUNNEL_EVENTS_CSV, index=False)
    transactions.to_csv(TRANSACTIONS_CSV, index=False)

    # experiment_assignments.csv is a convenience join of variant + outcome
    # flags per user, which is what the experimentation module reads.
    reached = funnel_events.pivot_table(
        index="user_id", columns="stage", values="event_date", aggfunc="count", fill_value=0
    ).astype(bool)
    experiment = users[["user_id", "experiment_variant"]].merge(
        reached, left_on="user_id", right_index=True, how="left"
    ).fillna(False)
    experiment.to_csv(EXPERIMENT_CSV, index=False)

    print(f"Generated {len(users)} users -> {USERS_CSV}")
    print(f"Generated {len(funnel_events)} funnel events -> {FUNNEL_EVENTS_CSV}")
    print(f"Generated {len(transactions)} transactions -> {TRANSACTIONS_CSV}")
    print(f"Generated experiment assignments -> {EXPERIMENT_CSV}")


if __name__ == "__main__":
    main()
