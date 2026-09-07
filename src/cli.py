"""Unified command-line entry point.

    python -m src.cli generate-data   # regenerate the synthetic datasets
    python -m src.cli quality         # data-quality report on job_postings.csv
    python -m src.cli profile         # dataset profile on job_postings.csv
    python -m src.cli anomalies       # anomaly detection on the salary column
    python -m src.cli funnel          # sign-up funnel + cohort breakdown
    python -m src.cli experiment      # A/B onboarding experiment results
    python -m src.cli business        # segment/channel business analysis
    python -m src.cli pipeline        # run the full ETL pipeline + report
"""
from __future__ import annotations

import argparse
import json

import pandas as pd

from . import anomaly, business, experiment, funnel, profiling, quality
from .config import EXPERIMENT_CSV, FUNNEL_EVENTS_CSV, JOB_POSTINGS_CSV, TRANSACTIONS_CSV, USERS_CSV
from .pipeline import run_pipeline


def cmd_generate_data(_args) -> None:
    from scripts.generate_synthetic_data import main as generate_main

    generate_main()


def cmd_quality(_args) -> None:
    df = pd.read_csv(JOB_POSTINGS_CSV)
    report = quality.run_quality_checks(df)
    print(json.dumps(report.to_dict(), indent=2, default=str))


def cmd_profile(_args) -> None:
    df = pd.read_csv(JOB_POSTINGS_CSV)
    print(json.dumps(profiling.profile_dataset(df), indent=2, default=str))


def cmd_anomalies(args) -> None:
    df = pd.read_csv(JOB_POSTINGS_CSV)
    print(json.dumps(anomaly.detect_anomalies(df, args.column), indent=2, default=str))


def cmd_funnel(_args) -> None:
    events = pd.read_csv(FUNNEL_EVENTS_CSV)
    users = pd.read_csv(USERS_CSV)
    print(funnel.funnel_counts(events).to_string(index=False))
    print()
    print("Cohort retention:")
    print(funnel.cohort_retention(events, users).to_string(index=False))


def cmd_experiment(_args) -> None:
    exp = pd.read_csv(EXPERIMENT_CSV)
    for stage in ["verification", "activation", "first_transaction"]:
        result = experiment.experiment_summary(exp, stage)
        print(f"--- {stage} ---")
        print(result["interpretation"])
        print()


def cmd_business(_args) -> None:
    transactions = pd.read_csv(TRANSACTIONS_CSV)
    print("Segment value:")
    print(business.segment_value(transactions).to_string())
    print()
    print("Incentive profitability:")
    print(json.dumps(business.incentive_profitability(transactions), indent=2, default=str))


def cmd_pipeline(args) -> None:
    run_pipeline(persist_to_db=not args.no_db)


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m src.cli", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("generate-data").set_defaults(func=cmd_generate_data)
    sub.add_parser("quality").set_defaults(func=cmd_quality)
    sub.add_parser("profile").set_defaults(func=cmd_profile)

    p_anom = sub.add_parser("anomalies")
    p_anom.add_argument("--column", default="salary")
    p_anom.set_defaults(func=cmd_anomalies)

    sub.add_parser("funnel").set_defaults(func=cmd_funnel)
    sub.add_parser("experiment").set_defaults(func=cmd_experiment)
    sub.add_parser("business").set_defaults(func=cmd_business)

    p_pipe = sub.add_parser("pipeline")
    p_pipe.add_argument("--no-db", action="store_true", help="skip PostgreSQL persistence")
    p_pipe.set_defaults(func=cmd_pipeline)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
