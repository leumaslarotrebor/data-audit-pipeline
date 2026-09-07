"""Central configuration.

All paths and the database URL are read from environment variables so the
pipeline runs the same way locally, in Docker and in CI. Nothing here is a
secret -- the default DATABASE_URL points at a local dev database and is
overridden in docker-compose / CI.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Project root = parent of src/
ROOT_DIR = Path(__file__).resolve().parent.parent

# Load a local .env if present (never committed -- see .env.example).
load_dotenv(ROOT_DIR / ".env")

DATA_RAW_DIR = ROOT_DIR / "data" / "raw"
DATA_SYNTHETIC_DIR = ROOT_DIR / "data" / "synthetic"
OUTPUTS_DIR = ROOT_DIR / "outputs"

JOB_POSTINGS_CSV = DATA_RAW_DIR / "job_postings.csv"
USERS_CSV = DATA_SYNTHETIC_DIR / "users.csv"
FUNNEL_EVENTS_CSV = DATA_SYNTHETIC_DIR / "funnel_events.csv"
TRANSACTIONS_CSV = DATA_SYNTHETIC_DIR / "transactions.csv"
EXPERIMENT_CSV = DATA_SYNTHETIC_DIR / "experiment_assignments.csv"

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/audit_pipeline",
)

# Fixed seed so every synthetic dataset and every random sampling step in
# this project is reproducible run to run.
RANDOM_SEED = 42

# Significance threshold used across the statistics / experimentation
# modules. Declared once so the whole project uses the same convention.
ALPHA = 0.05

OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
