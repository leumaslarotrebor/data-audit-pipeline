import pandas as pd

from src import experiment


def test_experiment_summary_detects_uplift():
    df = pd.DataFrame(
        {
            "experiment_variant": ["control"] * 500 + ["treatment"] * 500,
            "activation": [False] * 300 + [True] * 200 + [False] * 250 + [True] * 250,
        }
    )
    result = experiment.experiment_summary(df, "activation")
    assert result["n_control"] == 500
    assert result["n_treatment"] == 500
    assert result["conversions_control"] == 200
    assert result["conversions_treatment"] == 250
    assert result["absolute_difference"] > 0


def test_experiment_summary_missing_column_errors_cleanly():
    df = pd.DataFrame({"experiment_variant": ["control", "treatment"]})
    result = experiment.experiment_summary(df, "nonexistent_stage")
    assert "error" in result


def test_experiment_report_runs_multiple_stages():
    df = pd.DataFrame(
        {
            "experiment_variant": ["control", "treatment"] * 50,
            "verification": [True, False] * 50,
            "activation": [False, True] * 50,
        }
    )
    results = experiment.experiment_report(df, ["verification", "activation"])
    assert len(results) == 2
