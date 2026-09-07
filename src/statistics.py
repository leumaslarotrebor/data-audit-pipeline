"""Statistical analysis.

Each function answers one explicit question, computes it with scipy/numpy
(never hand-rolled approximations), and returns a dict with both the
number and a plain-language interpretation. Nothing here declares
significance without the calculation backing it.
"""
from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd
from scipy import stats

from .config import ALPHA


def descriptive_stats(series: pd.Series) -> dict:
    """What are the central tendency and spread of this numeric column?"""
    s = pd.to_numeric(series, errors="coerce").dropna()
    if s.empty:
        return {}
    return {
        "n": int(len(s)),
        "mean": round(float(s.mean()), 2),
        "median": float(s.median()),
        "std": round(float(s.std(ddof=1)), 2) if len(s) > 1 else 0.0,
        "variance": round(float(s.var(ddof=1)), 2) if len(s) > 1 else 0.0,
        "min": float(s.min()),
        "max": float(s.max()),
        "p25": float(s.quantile(0.25)),
        "p75": float(s.quantile(0.75)),
        "skew": round(float(s.skew()), 3) if len(s) > 2 else None,
    }


def confidence_interval_mean(series: pd.Series, confidence: float = 0.95) -> dict:
    """What range plausibly contains the true population mean?

    Uses a t-distribution interval (appropriate for a sample mean with
    unknown population variance), not a normal-approximation shortcut.
    """
    s = pd.to_numeric(series, errors="coerce").dropna()
    n = len(s)
    if n < 2:
        return {"error": "need at least 2 observations"}
    mean = s.mean()
    sem = stats.sem(s)
    lo, hi = stats.t.interval(confidence, df=n - 1, loc=mean, scale=sem)
    return {
        "n": int(n),
        "mean": round(float(mean), 2),
        "confidence": confidence,
        "ci_low": round(float(lo), 2),
        "ci_high": round(float(hi), 2),
        "interpretation": (
            f"We are {int(confidence * 100)}% confident the true mean lies "
            f"between {lo:.2f} and {hi:.2f}, based on a sample of {n}."
        ),
    }


def correlation(x: pd.Series, y: pd.Series, method: str = "pearson") -> dict:
    """Is there a linear (or monotonic) relationship between two numeric columns?"""
    paired = pd.concat([pd.to_numeric(x, errors="coerce"), pd.to_numeric(y, errors="coerce")], axis=1).dropna()
    if len(paired) < 3:
        return {"error": "need at least 3 paired observations"}
    a, b = paired.iloc[:, 0], paired.iloc[:, 1]
    if method == "pearson":
        r, p = stats.pearsonr(a, b)
    elif method == "spearman":
        r, p = stats.spearmanr(a, b)
    else:
        raise ValueError("method must be 'pearson' or 'spearman'")
    return {
        "method": method,
        "n": int(len(paired)),
        "r": round(float(r), 3),
        "p_value": round(float(p), 4),
        "significant_at_alpha": bool(p < ALPHA),
        "interpretation": _interpret_correlation(r, p),
    }


def _interpret_correlation(r: float, p: float) -> str:
    strength = (
        "negligible" if abs(r) < 0.1 else
        "weak" if abs(r) < 0.3 else
        "moderate" if abs(r) < 0.5 else
        "strong"
    )
    direction = "positive" if r > 0 else "negative"
    sig = "statistically significant" if p < ALPHA else "not statistically significant"
    return f"{strength} {direction} correlation (r={r:.2f}), {sig} at alpha={ALPHA}."


def two_sample_ttest(a: pd.Series, b: pd.Series, equal_var: bool = False) -> dict:
    """Do two groups have different means? (Welch's t-test by default,
    which does not assume equal variances -- the safer default.)"""
    a = pd.to_numeric(a, errors="coerce").dropna()
    b = pd.to_numeric(b, errors="coerce").dropna()
    if len(a) < 2 or len(b) < 2:
        return {"error": "each group needs at least 2 observations"}
    t_stat, p = stats.ttest_ind(a, b, equal_var=equal_var)
    return {
        "test": "Welch's t-test" if not equal_var else "Student's t-test",
        "n_a": int(len(a)),
        "n_b": int(len(b)),
        "mean_a": round(float(a.mean()), 2),
        "mean_b": round(float(b.mean()), 2),
        "t_statistic": round(float(t_stat), 3),
        "p_value": round(float(p), 4),
        "significant_at_alpha": bool(p < ALPHA),
        "interpretation": (
            f"The difference in means ({a.mean():.2f} vs {b.mean():.2f}) is "
            f"{'statistically significant' if p < ALPHA else 'not statistically significant'} "
            f"at alpha={ALPHA} (p={p:.4f})."
        ),
    }


def chi_square_test(observed: pd.DataFrame) -> dict:
    """Are two categorical variables associated? Expects a contingency table
    (rows = categories of var A, columns = categories of var B, cells =
    counts)."""
    chi2, p, dof, expected = stats.chi2_contingency(observed)
    return {
        "test": "chi-square test of independence",
        "chi2_statistic": round(float(chi2), 3),
        "degrees_of_freedom": int(dof),
        "p_value": round(float(p), 4),
        "significant_at_alpha": bool(p < ALPHA),
        "interpretation": (
            f"The variables are {'associated' if p < ALPHA else 'not shown to be associated'} "
            f"at alpha={ALPHA} (p={p:.4f})."
        ),
    }


def two_proportion_ztest(
    successes_a: int, n_a: int, successes_b: int, n_b: int
) -> dict:
    """Do two groups convert / succeed at different rates?

    Standard two-proportion z-test with a pooled variance estimate under
    the null hypothesis that both groups share one true rate.
    """
    if n_a == 0 or n_b == 0:
        return {"error": "group size must be > 0"}
    p_a, p_b = successes_a / n_a, successes_b / n_b
    p_pool = (successes_a + successes_b) / (n_a + n_b)
    se = np.sqrt(p_pool * (1 - p_pool) * (1 / n_a + 1 / n_b))
    if se == 0:
        return {"error": "zero variance -- identical degenerate proportions"}
    z = (p_b - p_a) / se
    p_value = 2 * (1 - stats.norm.cdf(abs(z)))

    # 95% CI for the difference (unpooled SE, the standard choice for a CI)
    se_diff = np.sqrt(p_a * (1 - p_a) / n_a + p_b * (1 - p_b) / n_b)
    diff = p_b - p_a
    ci_low, ci_high = diff - 1.96 * se_diff, diff + 1.96 * se_diff

    relative_uplift = (diff / p_a) if p_a > 0 else None

    return {
        "test": "two-proportion z-test",
        "rate_a": round(p_a, 4),
        "rate_b": round(p_b, 4),
        "absolute_difference": round(diff, 4),
        "relative_uplift_pct": round(relative_uplift * 100, 2) if relative_uplift is not None else None,
        "ci_95_low": round(float(ci_low), 4),
        "ci_95_high": round(float(ci_high), 4),
        "z_statistic": round(float(z), 3),
        "p_value": round(float(p_value), 4),
        "significant_at_alpha": bool(p_value < ALPHA),
        "interpretation": (
            f"Rate B ({p_b:.2%}) vs rate A ({p_a:.2%}): absolute difference "
            f"{diff:+.2%} (95% CI [{ci_low:+.2%}, {ci_high:+.2%}]). This is "
            f"{'statistically significant' if p_value < ALPHA else 'not statistically significant'} "
            f"at alpha={ALPHA} (p={p_value:.4f})."
        ),
    }
