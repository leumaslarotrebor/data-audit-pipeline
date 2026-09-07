"""FastAPI application.

Exposes the pipeline's quality, profiling, anomaly, funnel, experiment and
business modules as read/trigger endpoints. This replaces the original
project's two endpoints (`/run-audit`, `/results`) with a wider surface
while keeping the same "trigger a run, then fetch stored results" shape.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
from fastapi import FastAPI, HTTPException

from src import anomaly, business, experiment, funnel, profiling, quality
from src.config import EXPERIMENT_CSV, FUNNEL_EVENTS_CSV, JOB_POSTINGS_CSV, TRANSACTIONS_CSV, USERS_CSV
from src.db import fetch_recent, get_engine, init_db, save_anomaly_run, save_profiling_run, save_quality_run

app = FastAPI(
    title="Data Audit & Analytics Pipeline API",
    description="Data quality, profiling, anomaly detection and product/business analytics over a "
    "sample job-postings dataset and a synthetic fintech-style sign-up funnel.",
    version="2.0.0",
)


def _engine():
    return get_engine()


@app.on_event("startup")
def _startup() -> None:
    try:
        init_db(_engine())
    except Exception:
        # DB may be unavailable in some environments (e.g. read-only demo);
        # endpoints that don't need it still work.
        pass


@app.post("/run-audit")
def run_audit():
    df = pd.read_csv(JOB_POSTINGS_CSV)
    report = quality.run_quality_checks(df)
    try:
        save_quality_run(_engine(), "job_postings", report.to_dict())
    except Exception:
        pass
    return report.to_dict()


@app.get("/results")
def get_results(limit: int = 20):
    try:
        return {"results": fetch_recent(_engine(), "quality_runs", limit)}
    except Exception as exc:
        raise HTTPException(503, f"database unavailable: {exc}")


@app.get("/profile")
def get_profile():
    df = pd.read_csv(JOB_POSTINGS_CSV)
    profile = profiling.profile_dataset(df)
    try:
        save_profiling_run(_engine(), "job_postings", profile)
    except Exception:
        pass
    return profile


@app.get("/anomalies/{column}")
def get_anomalies(column: str):
    df = pd.read_csv(JOB_POSTINGS_CSV)
    if column not in df.columns:
        raise HTTPException(404, f"column '{column}' not found")
    result = anomaly.detect_anomalies(df, column)
    try:
        save_anomaly_run(_engine(), "job_postings", column, result)
    except Exception:
        pass
    return result


@app.get("/funnel")
def get_funnel():
    events = pd.read_csv(FUNNEL_EVENTS_CSV)
    return funnel.funnel_counts(events).to_dict(orient="records")


@app.get("/funnel/by/{dimension}")
def get_funnel_by_dimension(dimension: str):
    events = pd.read_csv(FUNNEL_EVENTS_CSV)
    users = pd.read_csv(USERS_CSV)
    if dimension not in users.columns:
        raise HTTPException(404, f"dimension '{dimension}' not found on users table")
    return funnel.funnel_by_dimension(events, users, dimension).to_dict(orient="index")


@app.get("/experiment/{outcome_stage}")
def get_experiment(outcome_stage: str):
    exp = pd.read_csv(EXPERIMENT_CSV)
    result = experiment.experiment_summary(exp, outcome_stage)
    if "error" in result:
        raise HTTPException(400, result["error"])
    return result


@app.get("/business/segment-value")
def get_segment_value():
    transactions = pd.read_csv(TRANSACTIONS_CSV)
    return business.segment_value(transactions).to_dict(orient="index")


@app.get("/business/incentive-profitability")
def get_incentive_profitability():
    transactions = pd.read_csv(TRANSACTIONS_CSV)
    return business.incentive_profitability(transactions)


@app.get("/health")
def health():
    return {"status": "ok"}
