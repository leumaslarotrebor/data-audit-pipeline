import pandas as pd

from src import funnel


def make_events():
    return pd.DataFrame(
        {
            "user_id": [1, 2, 3, 1, 2, 1],
            "stage": ["signup", "signup", "signup", "verification", "verification", "activation"],
            "event_date": ["2026-01-01"] * 6,
        }
    )


def make_users():
    return pd.DataFrame(
        {
            "user_id": [1, 2, 3],
            "acquisition_channel": ["organic", "paid_social", "organic"],
            "signup_date": ["2026-01-01", "2026-01-15", "2026-02-01"],
        }
    )


def test_funnel_counts_decreasing_monotonically():
    counts = funnel.funnel_counts(make_events(), stages=["signup", "verification", "activation"])
    assert counts["users"].tolist() == [3, 2, 1]
    assert counts.loc[0, "step_conversion_pct"] == 100.0
    assert counts.loc[1, "step_conversion_pct"] == pytest_approx(66.67)


def pytest_approx(value, tol=0.1):
    class _Approx:
        def __eq__(self, other):
            return abs(other - value) < tol
    return _Approx()


def test_funnel_by_dimension_has_conversion_column():
    result = funnel.funnel_by_dimension(
        make_events(), make_users(), "acquisition_channel", stages=["signup", "verification", "activation"]
    )
    assert "overall_conversion_pct" in result.columns


def test_cohort_retention_groups_by_month():
    events = make_events().copy()
    events = pd.concat(
        [events, pd.DataFrame({"user_id": [1], "stage": ["retained_day30"], "event_date": ["2026-01-31"]})]
    )
    result = funnel.cohort_retention(events, make_users())
    assert "retention_pct" in result.columns
    assert result["cohort_size"].sum() == 3
