"""Anomaly detection.

Two independent, well-understood statistical methods are implemented
rather than one, because they catch different things: IQR is robust to
extreme outliers and skew (good for small, messy business data like
salaries); z-score assumes rough normality and is the more standard
"how many std devs away" measure. Every flagged value carries the record
it came from, the method, and the threshold that flagged it, so the
result is auditable rather than a bare list of numbers.
"""
from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd


def iqr_anomalies(df: pd.DataFrame, column: str, k: float = 1.5) -> pd.DataFrame:
    """Flag values outside [Q1 - k*IQR, Q3 + k*IQR]. k=1.5 is the
    conventional Tukey fence."""
    s = pd.to_numeric(df[column], errors="coerce")
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    iqr = q3 - q1
    lower, upper = q1 - k * iqr, q3 + k * iqr
    mask = (s < lower) | (s > upper)
    flagged = df.loc[mask.fillna(False)].copy()
    flagged["anomaly_method"] = "IQR"
    flagged["anomaly_column"] = column
    flagged["anomaly_reason"] = flagged[column].apply(
        lambda v: f"{v} outside fence [{lower:.2f}, {upper:.2f}]"
    )
    flagged["lower_bound"] = round(lower, 2)
    flagged["upper_bound"] = round(upper, 2)
    return flagged


def zscore_anomalies(df: pd.DataFrame, column: str, threshold: float = 2.5) -> pd.DataFrame:
    """Flag values more than `threshold` standard deviations from the mean."""
    s = pd.to_numeric(df[column], errors="coerce")
    mean, std = s.mean(), s.std(ddof=1)
    if not std or np.isnan(std):
        return df.iloc[0:0].copy()
    z = (s - mean) / std
    mask = z.abs() > threshold
    flagged = df.loc[mask.fillna(False)].copy()
    flagged["anomaly_method"] = "z-score"
    flagged["anomaly_column"] = column
    flagged["z_score"] = round(z.loc[mask.fillna(False)], 2)
    flagged["anomaly_reason"] = flagged["z_score"].apply(
        lambda z_: f"z={z_} exceeds threshold {threshold}"
    )
    return flagged


def detect_anomalies(
    df: pd.DataFrame, column: str, methods: Optional[list[str]] = None
) -> dict:
    """Run the requested methods and return a combined, deduplicated,
    auditable result keyed by original row index."""
    methods = methods or ["iqr", "zscore"]
    results = {}
    if "iqr" in methods:
        results["iqr"] = iqr_anomalies(df, column)
    if "zscore" in methods:
        results["zscore"] = zscore_anomalies(df, column)

    flagged_indices = set()
    records = []
    for method, flagged_df in results.items():
        for idx, row in flagged_df.iterrows():
            flagged_indices.add(idx)
            records.append(
                {
                    "row_index": int(idx),
                    "value": row[column],
                    "method": row["anomaly_method"],
                    "reason": row["anomaly_reason"],
                }
            )

    return {
        "column": column,
        "methods_used": methods,
        "rows_flagged": len(flagged_indices),
        "total_rows": len(df),
        "flagged_pct": round(100 * len(flagged_indices) / len(df), 2) if len(df) else 0.0,
        "records": records,
    }
