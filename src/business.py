"""Business / unit-economics analysis on the synthetic transactions dataset.

All monetary figures are derived from synthetic transaction data generated
with a fixed random seed (see scripts/generate_synthetic_data.py) --
illustrative unit economics, not real revenue, cost or company figures.
"""
from __future__ import annotations

import pandas as pd


def segment_value(transactions: pd.DataFrame) -> pd.DataFrame:
    """Which segment is most valuable, per converted user, on this
    synthetic transaction sample?"""
    g = transactions.groupby("segment").agg(
        users=("user_id", "nunique"),
        total_revenue=("revenue", "sum"),
        avg_transaction_value=("transaction_amount", "mean"),
        total_incentive_cost=("acquisition_incentive_cost", "sum"),
    )
    g["revenue_per_user"] = round(g["total_revenue"] / g["users"], 4)
    g["net_margin"] = round(g["total_revenue"] - g["total_incentive_cost"], 2)
    return g.sort_values("revenue_per_user", ascending=False).round(2)


def channel_efficiency(transactions: pd.DataFrame) -> pd.DataFrame:
    """Which acquisition channel converts most efficiently, revenue-wise,
    net of its incentive cost?"""
    g = transactions.groupby("acquisition_channel").agg(
        converted_users=("user_id", "nunique"),
        total_revenue=("revenue", "sum"),
        total_incentive_cost=("acquisition_incentive_cost", "sum"),
    )
    g["net_revenue"] = round(g["total_revenue"] - g["total_incentive_cost"], 2)
    g["net_revenue_per_user"] = round(g["net_revenue"] / g["converted_users"], 4)
    return g.sort_values("net_revenue_per_user", ascending=False).round(2)


def country_breakdown(transactions: pd.DataFrame) -> pd.DataFrame:
    g = transactions.groupby("country").agg(
        converted_users=("user_id", "nunique"),
        total_revenue=("revenue", "sum"),
        avg_transaction_value=("transaction_amount", "mean"),
    )
    return g.sort_values("total_revenue", ascending=False).round(2)


def incentive_profitability(transactions: pd.DataFrame) -> dict:
    """A simple ad-hoc question of the kind the role description mentions
    ("incentive profitability"): for each acquisition channel, does the
    revenue collected from converted users exceed what was spent
    acquiring them (on this synthetic snapshot only -- a real analysis
    would need full CAC, not just the incentive line item, and a longer
    revenue horizon than one first transaction)?"""
    ce = channel_efficiency(transactions)
    profitable = ce[ce["net_revenue"] > 0].index.tolist()
    unprofitable = ce[ce["net_revenue"] <= 0].index.tolist()
    return {
        "profitable_channels": profitable,
        "unprofitable_channels": unprofitable,
        "table": ce.to_dict(orient="index"),
        "caveat": (
            "Based only on first-transaction revenue and incentive cost in "
            "the synthetic sample; does not include lifetime value, "
            "operational cost, or fraud/risk cost."
        ),
    }
