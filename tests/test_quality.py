import pandas as pd

from src import quality


def make_df():
    return pd.DataFrame(
        {
            "a": [1, 2, None, 4],
            "b": ["x", "y", "z", "x"],
            "salary": [50000, 60000, -10, 999999999],
            "posted_date": ["2024-01-01", "not-a-date", "2024-02-01", None],
        }
    )


def test_completeness_counts_nulls_correctly():
    df = make_df()
    result = quality.completeness(df)
    assert result["per_column"]["a"]["non_null"] == 3
    assert result["per_column"]["a"]["completeness_pct"] == 75.0


def test_validity_flags_negative_salary():
    df = make_df()
    result = quality.validity(df, rules={"salary": quality._NUMERIC_NON_NEGATIVE})
    assert result["per_column"]["salary"]["checked"] == 4
    assert result["per_column"]["salary"]["valid"] == 3  # -10 is invalid


def test_validity_flags_bad_dates():
    df = make_df()
    result = quality.validity(df, rules={"posted_date": quality._DATE_ISO})
    assert result["per_column"]["posted_date"]["valid"] == 2  # "not-a-date" fails


def test_uniqueness_detects_duplicate_rows():
    df = pd.DataFrame({"a": [1, 1, 2], "b": ["x", "x", "y"]})
    result = quality.uniqueness(df)
    assert result["duplicate_rows"] == 1


def test_consistency_flags_out_of_range_salary():
    df = make_df()
    result = quality.consistency(df)
    check = result["checks"]["salary_in_plausible_range"]
    assert check["consistent"] == 2  # 50000 and 60000 in range; -10 and 999999999 not


def test_run_quality_checks_produces_bounded_score():
    df = make_df()
    report = quality.run_quality_checks(df, rules={"salary": quality._NUMERIC_NON_NEGATIVE})
    assert 0 <= report.quality_score <= 100
