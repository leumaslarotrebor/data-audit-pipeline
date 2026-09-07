import pandas as pd
import pytest

from src import statistics as stats_mod


def test_descriptive_stats_basic():
    s = pd.Series([1, 2, 3, 4, 5])
    result = stats_mod.descriptive_stats(s)
    assert result["mean"] == 3.0
    assert result["median"] == 3.0
    assert result["n"] == 5


def test_confidence_interval_contains_mean():
    s = pd.Series([10, 12, 11, 13, 9, 10, 14])
    result = stats_mod.confidence_interval_mean(s)
    assert result["ci_low"] < result["mean"] < result["ci_high"]


def test_correlation_detects_perfect_positive_relationship():
    x = pd.Series([1, 2, 3, 4, 5])
    y = pd.Series([2, 4, 6, 8, 10])
    result = stats_mod.correlation(x, y)
    assert result["r"] == pytest.approx(1.0, abs=1e-6)
    assert result["significant_at_alpha"] is True


def test_ttest_detects_clear_mean_difference():
    a = pd.Series([1, 2, 1, 2, 1, 2])
    b = pd.Series([10, 11, 10, 11, 10, 11])
    result = stats_mod.two_sample_ttest(a, b)
    assert result["significant_at_alpha"] is True


def test_ttest_no_difference_when_groups_identical_distribution():
    a = pd.Series([5, 5, 5, 5, 5, 5])
    b = pd.Series([5, 5, 5, 5, 5, 5])
    result = stats_mod.two_sample_ttest(a, b)
    assert "error" not in result  # degenerate but should not crash


def test_two_proportion_ztest_detects_uplift():
    result = stats_mod.two_proportion_ztest(successes_a=100, n_a=1000, successes_b=150, n_b=1000)
    assert result["absolute_difference"] == pytest.approx(0.05, abs=1e-6)
    assert result["significant_at_alpha"] is True


def test_two_proportion_ztest_no_difference():
    result = stats_mod.two_proportion_ztest(successes_a=100, n_a=1000, successes_b=101, n_b=1000)
    assert result["significant_at_alpha"] is False


def test_chi_square_test_runs():
    table = pd.DataFrame([[50, 30], [20, 60]])
    result = stats_mod.chi_square_test(table)
    assert "p_value" in result
