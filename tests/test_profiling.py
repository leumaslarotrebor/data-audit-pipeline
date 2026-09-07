import pandas as pd

from src import profiling


def test_profile_dataset_shape():
    df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "y"]})
    profile = profiling.profile_dataset(df)
    assert profile["row_count"] == 3
    assert profile["column_count"] == 2


def test_numeric_column_gets_numeric_stats():
    df = pd.DataFrame({"a": [1, 2, 3, 4, 5]})
    profile = profiling.profile_dataset(df)
    assert profile["columns"]["a"]["inferred_type"] == "numeric"
    assert profile["columns"]["a"]["stats"]["mean"] == 3.0


def test_categorical_column_gets_top_values():
    df = pd.DataFrame({"b": ["x", "x", "y", "z"]})
    profile = profiling.profile_dataset(df)
    assert profile["columns"]["b"]["inferred_type"] == "categorical/text"
    assert profile["columns"]["b"]["stats"]["top_values"]["x"] == 2


def test_missing_values_counted():
    df = pd.DataFrame({"a": [1, None, 3]})
    profile = profiling.profile_dataset(df)
    assert profile["columns"]["a"]["missing_count"] == 1
    assert round(profile["columns"]["a"]["missing_pct"], 2) == 33.33
