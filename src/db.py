"""PostgreSQL persistence layer.

Keeps the original project's idea (store audit results with a timestamp,
query them back) and extends it to the new result types produced by the
upgraded pipeline. Each table stores one JSON blob per run plus a couple
of indexed scalar columns, which keeps the schema simple while remaining
queryable for the headline numbers.
"""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from .config import DATABASE_URL

_SCHEMA = """
CREATE TABLE IF NOT EXISTS quality_runs (
    id SERIAL PRIMARY KEY,
    dataset_name VARCHAR(100) NOT NULL,
    run_at TIMESTAMP NOT NULL,
    quality_score FLOAT NOT NULL,
    report_json JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS profiling_runs (
    id SERIAL PRIMARY KEY,
    dataset_name VARCHAR(100) NOT NULL,
    run_at TIMESTAMP NOT NULL,
    row_count INTEGER NOT NULL,
    column_count INTEGER NOT NULL,
    profile_json JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS anomaly_runs (
    id SERIAL PRIMARY KEY,
    dataset_name VARCHAR(100) NOT NULL,
    column_name VARCHAR(100) NOT NULL,
    run_at TIMESTAMP NOT NULL,
    rows_flagged INTEGER NOT NULL,
    result_json JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS experiment_runs (
    id SERIAL PRIMARY KEY,
    outcome_metric VARCHAR(100) NOT NULL,
    run_at TIMESTAMP NOT NULL,
    p_value FLOAT NOT NULL,
    significant BOOLEAN NOT NULL,
    result_json JSONB NOT NULL
);
"""


def get_engine(database_url: Optional[str] = None) -> Engine:
    return create_engine(database_url or DATABASE_URL)


def init_db(engine: Engine) -> None:
    with engine.connect() as conn:
        for statement in _SCHEMA.strip().split(";\n\n"):
            if statement.strip():
                conn.execute(text(statement))
        conn.commit()


def save_quality_run(engine: Engine, dataset_name: str, report: dict[str, Any]) -> None:
    with engine.connect() as conn:
        conn.execute(
            text(
                """
                INSERT INTO quality_runs (dataset_name, run_at, quality_score, report_json)
                VALUES (:name, :run_at, :score, :report)
                """
            ),
            {
                "name": dataset_name,
                "run_at": datetime.now(),
                "score": report["quality_score"],
                "report": json.dumps(report),
            },
        )
        conn.commit()


def save_profiling_run(engine: Engine, dataset_name: str, profile: dict[str, Any]) -> None:
    with engine.connect() as conn:
        conn.execute(
            text(
                """
                INSERT INTO profiling_runs (dataset_name, run_at, row_count, column_count, profile_json)
                VALUES (:name, :run_at, :rows, :cols, :profile)
                """
            ),
            {
                "name": dataset_name,
                "run_at": datetime.now(),
                "rows": profile["row_count"],
                "cols": profile["column_count"],
                "profile": json.dumps(profile),
            },
        )
        conn.commit()


def save_anomaly_run(engine: Engine, dataset_name: str, column: str, result: dict[str, Any]) -> None:
    with engine.connect() as conn:
        conn.execute(
            text(
                """
                INSERT INTO anomaly_runs (dataset_name, column_name, run_at, rows_flagged, result_json)
                VALUES (:name, :col, :run_at, :flagged, :result)
                """
            ),
            {
                "name": dataset_name,
                "col": column,
                "run_at": datetime.now(),
                "flagged": result["rows_flagged"],
                "result": json.dumps(result),
            },
        )
        conn.commit()


def save_experiment_run(engine: Engine, result: dict[str, Any]) -> None:
    if "error" in result:
        return
    with engine.connect() as conn:
        conn.execute(
            text(
                """
                INSERT INTO experiment_runs (outcome_metric, run_at, p_value, significant, result_json)
                VALUES (:metric, :run_at, :p, :sig, :result)
                """
            ),
            {
                "metric": result["outcome_metric"],
                "run_at": datetime.now(),
                "p": result["p_value"],
                "sig": result["significant_at_alpha"],
                "result": json.dumps(result),
            },
        )
        conn.commit()


def fetch_recent(engine: Engine, table: str, limit: int = 20) -> list[dict]:
    allowed = {"quality_runs", "profiling_runs", "anomaly_runs", "experiment_runs"}
    if table not in allowed:
        raise ValueError(f"table must be one of {allowed}")
    with engine.connect() as conn:
        result = conn.execute(text(f"SELECT * FROM {table} ORDER BY run_at DESC LIMIT :limit"), {"limit": limit})
        return [dict(row._mapping) for row in result]
