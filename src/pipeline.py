"""End-to-end pipeline orchestration.

    Input (CSV) -> Validate/Clean -> Quality checks -> Profiling
                -> Anomaly detection -> Load to PostgreSQL
                -> Product/business/experiment analysis -> Report

Runnable as a script (`python -m src.pipeline`) or a Docker/CI step.
Every step is a plain function so it can also be unit-tested in
isolation (see tests/).
"""
from __future__ import annotations

import argparse
import logging

import pandas as pd

from . import anomaly, business, experiment, funnel, quality, profiling, statistics as stats_mod
from .config import (
    EXPERIMENT_CSV,
    FUNNEL_EVENTS_CSV,
    JOB_POSTINGS_CSV,
    TRANSACTIONS_CSV,
    USERS_CSV,
)
from .db import (
    get_engine,
    init_db,
    save_anomaly_run,
    save_experiment_run,
    save_profiling_run,
    save_quality_run,
)
from .report import build_report

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("pipeline")


def load_job_postings() -> pd.DataFrame:
    return pd.read_csv(JOB_POSTINGS_CSV)


def run_data_quality_stage(df: pd.DataFrame) -> quality.QualityReport:
    log.info("Running data quality checks...")
    report = quality.run_quality_checks(df)
    log.info("Quality score: %.2f / 100", report.quality_score)
    return report


def run_profiling_stage(df: pd.DataFrame) -> dict:
    log.info("Profiling dataset...")
    return profiling.profile_dataset(df)


def run_anomaly_stage(df: pd.DataFrame, column: str = "salary") -> dict:
    log.info("Detecting anomalies in '%s'...", column)
    result = anomaly.detect_anomalies(df, column)
    log.info("Flagged %s / %s rows", result["rows_flagged"], result["total_rows"])
    return result


def run_product_analytics_stage() -> dict:
    log.info("Running product/funnel/experiment/business analysis on synthetic data...")
    users = pd.read_csv(USERS_CSV)
    events = pd.read_csv(FUNNEL_EVENTS_CSV)
    transactions = pd.read_csv(TRANSACTIONS_CSV)
    exp = pd.read_csv(EXPERIMENT_CSV)

    funnel_table = funnel.funnel_counts(events)
    by_channel = funnel.funnel_by_dimension(events, users, "acquisition_channel")
    by_segment = funnel.funnel_by_dimension(events, users, "segment")
    cohorts = funnel.cohort_retention(events, users)

    exp_results = experiment.experiment_report(exp, ["verification", "activation", "first_transaction"])

    seg_value = business.segment_value(transactions)
    chan_eff = business.channel_efficiency(transactions)
    incentive = business.incentive_profitability(transactions)

    salary_stats = stats_mod.descriptive_stats(pd.read_csv(JOB_POSTINGS_CSV)["salary"])

    return {
        "funnel_overall": funnel_table,
        "funnel_by_channel": by_channel,
        "funnel_by_segment": by_segment,
        "cohort_retention": cohorts,
        "experiment_results": exp_results,
        "segment_value": seg_value,
        "channel_efficiency": chan_eff,
        "incentive_profitability": incentive,
        "job_salary_stats": salary_stats,
    }


def run_pipeline(persist_to_db: bool = True) -> dict:
    df = load_job_postings()

    quality_report = run_data_quality_stage(df)
    profile = run_profiling_stage(df)
    anomalies = run_anomaly_stage(df)
    product = run_product_analytics_stage()

    if persist_to_db:
        try:
            engine = get_engine()
            init_db(engine)
            save_quality_run(engine, "job_postings", quality_report.to_dict())
            save_profiling_run(engine, "job_postings", profile)
            save_anomaly_run(engine, "job_postings", "salary", anomalies)
            for result in product["experiment_results"]:
                save_experiment_run(engine, result)
            log.info("Persisted results to PostgreSQL.")
        except Exception as exc:  # pragma: no cover - environment-dependent
            log.warning("Skipping database persistence: %s", exc)

    report_path = build_report(quality_report, profile, anomalies, product)
    log.info("Report written to %s", report_path)

    return {
        "quality": quality_report.to_dict(),
        "profile": profile,
        "anomalies": anomalies,
        "product": product,
        "report_path": str(report_path),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the full data audit & analytics pipeline")
    parser.add_argument("--no-db", action="store_true", help="skip PostgreSQL persistence")
    args = parser.parse_args()
    run_pipeline(persist_to_db=not args.no_db)


if __name__ == "__main__":
    main()
