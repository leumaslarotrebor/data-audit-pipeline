"""Data profiling.

Produces the kind of summary someone opening an unfamiliar dataset needs
before trusting or analysing it: shape, types, missingness, duplication,
distributions and per-column summary statistics.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def _numeric_summary(series: pd.Series) -> dict[str, Any]:
    s = pd.to_numeric(series, errors="coerce").dropna()
    if s.empty:
        return {}
    return {
        "min": float(s.min()),
        "max": float(s.max()),
        "mean": round(float(s.mean()), 2),
        "median": float(s.median()),
        "std": round(float(s.std(ddof=1)), 2) if len(s) > 1 else 0.0,
        "p25": float(s.quantile(0.25)),
        "p75": float(s.quantile(0.75)),
    }


def _categorical_summary(series: pd.Series, top_n: int = 5) -> dict[str, Any]:
    s = series.dropna().astype(str)
    if s.empty:
        return {}
    counts = s.value_counts().head(top_n)
    return {"top_values": counts.to_dict()}


def profile_column(series: pd.Series) -> dict[str, Any]:
    n = len(series)
    missing = int(series.isna().sum())
    present = series.dropna()
    numeric = pd.to_numeric(series, errors="coerce")
    is_numeric_like = numeric.notna().sum() >= max(1, int(0.8 * len(present))) if len(present) else False

    col_profile: dict[str, Any] = {
        "dtype": str(series.dtype),
        "row_count": n,
        "missing_count": missing,
        "missing_pct": round(100 * missing / n, 2) if n else 0.0,
        "unique_count": int(present.nunique()),
    }

    if is_numeric_like:
        col_profile["inferred_type"] = "numeric"
        col_profile["stats"] = _numeric_summary(present)
    else:
        col_profile["inferred_type"] = "categorical/text"
        col_profile["stats"] = _categorical_summary(present)

    return col_profile


def profile_dataset(df: pd.DataFrame) -> dict[str, Any]:
    """Full profile: shape, duplicates, and a per-column breakdown."""
    return {
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "duplicate_rows": int(df.duplicated().sum()),
        "columns": {col: profile_column(df[col]) for col in df.columns},
    }


def profile_to_flat_table(profile: dict[str, Any]) -> pd.DataFrame:
    """Flatten a profile dict into a table for display/CSV export."""
    rows = []
    for col, p in profile["columns"].items():
        row = {
            "column": col,
            "dtype": p["dtype"],
            "inferred_type": p["inferred_type"],
            "missing_pct": p["missing_pct"],
            "unique_count": p["unique_count"],
        }
        if p["inferred_type"] == "numeric" and p["stats"]:
            row.update({f"stat_{k}": v for k, v in p["stats"].items()})
        rows.append(row)
    return pd.DataFrame(rows)
