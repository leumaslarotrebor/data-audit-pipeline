import pandas as pd

from src import anomaly


def test_iqr_flags_extreme_outlier():
    df = pd.DataFrame({"salary": [50000, 52000, 51000, 49000, 53000, 5000000]})
    flagged = anomaly.iqr_anomalies(df, "salary")
    assert 5000000 in flagged["salary"].values


def test_iqr_does_not_flag_tight_cluster():
    df = pd.DataFrame({"salary": [50000, 51000, 49000, 50500, 49500]})
    flagged = anomaly.iqr_anomalies(df, "salary")
    assert flagged.empty


def test_zscore_flags_extreme_outlier():
    df = pd.DataFrame({"salary": [50000, 51000, 49000, 50500, 49500, 9000000]})
    flagged = anomaly.zscore_anomalies(df, "salary", threshold=2.0)
    assert 9000000 in flagged["salary"].values


def test_detect_anomalies_returns_auditable_records():
    df = pd.DataFrame({"salary": [50000, 51000, 49000, 50500, 49500, 9000000]})
    result = anomaly.detect_anomalies(df, "salary")
    assert result["rows_flagged"] >= 1
    assert all("reason" in r for r in result["records"])
    assert all("method" in r for r in result["records"])
