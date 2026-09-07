"""A/B testing and experimentation.

Analyses the synthetic onboarding experiment: control (existing onboarding)
vs treatment (simplified onboarding), assigned 50/50 at signup. Every
number below is computed from data/synthetic/experiment_assignments.csv --
none of it is asserted in advance.
"""
from __future__ import annotations

import pandas as pd

from .config import ALPHA
from .statistics import two_proportion_ztest


def experiment_summary(experiment: pd.DataFrame, outcome_stage: str) -> dict:
    """Compare conversion to `outcome_stage` between control and treatment."""
    if outcome_stage not in experiment.columns:
        return {"error": f"'{outcome_stage}' is not a column in the experiment table"}

    control = experiment[experiment["experiment_variant"] == "control"]
    treatment = experiment[experiment["experiment_variant"] == "treatment"]

    n_a, n_b = len(control), len(treatment)
    s_a = int(control[outcome_stage].astype(bool).sum())
    s_b = int(treatment[outcome_stage].astype(bool).sum())

    result = two_proportion_ztest(s_a, n_a, s_b, n_b)
    result.update(
        {
            "outcome_metric": outcome_stage,
            "control_group": "control (existing onboarding)",
            "treatment_group": "treatment (simplified onboarding)",
            "n_control": n_a,
            "n_treatment": n_b,
            "conversions_control": s_a,
            "conversions_treatment": s_b,
        }
    )
    return result


def experiment_report(experiment: pd.DataFrame, outcome_stages: list[str]) -> list[dict]:
    """Run experiment_summary across each funnel stage that matters for the
    hypothesis (e.g. verification and activation, the stages a simplified
    onboarding flow would plausibly change), so the write-up can separate
    statistical significance from practical/business significance stage
    by stage."""
    return [experiment_summary(experiment, stage) for stage in outcome_stages]


def minimum_detectable_effect_note(n_per_arm: int, baseline_rate: float) -> str:
    """A short, honest note on statistical power -- included because a
    non-significant result with a small sample is not the same claim as
    "no effect exists"."""
    return (
        f"With ~{n_per_arm} users per arm and a baseline rate of "
        f"{baseline_rate:.0%}, this experiment is powered to reliably detect "
        f"only moderate-to-large absolute effects (roughly a few percentage "
        f"points). A smaller true effect could exist but not reach "
        f"significance at alpha={ALPHA} with this sample size."
    )
