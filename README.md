# Data Quality & Analytics Pipeline

An end-to-end Python data/analytics system: raw data → profiling → data
quality checks → transformation → PostgreSQL → statistical analysis →
anomaly detection → product funnel analysis → experimentation → business
analysis → dashboard/API reporting. It started as a small data-quality
audit script and was expanded, on the same foundation, into the workflow
described below.

## Why I Built This

The original version of this repository detected null values and
duplicate rows in a CSV and stored the results in PostgreSQL — a
reasonable data-quality check, but a narrow slice of what a data
analyst/scientist actually does day to day. I wanted to move beyond
simply detecting bad data and demonstrate the complete workflow: from
understanding data quality, to analysing behaviour, testing hypotheses,
and communicating business-facing insights. Everything below is built on
top of that original pipeline rather than replacing it.

## What It Demonstrates

Only technologies and techniques that actually exist in this repository
are listed.

### Data Engineering
- Python, Pandas
- ETL pipeline orchestration (`src/pipeline.py`)
- PostgreSQL persistence via SQLAlchemy, parameterised SQL
- Reproducible, seeded synthetic-data generation
- A CLI for every stage of the pipeline

### Data Quality
- Completeness, validity, uniqueness, consistency, timeliness
- Dataset profiling (types, missingness, distributions, summary stats)
- Anomaly detection (IQR and z-score)

### Statistics
- Descriptive statistics and distributions
- Confidence intervals (t-distribution)
- Pearson / Spearman correlation
- Welch's t-test, chi-square test of independence
- Two-proportion z-test with confidence interval on the difference

### Product Analytics
- Funnel conversion and stage drop-off
- Cohort analysis and day-30 retention
- Segmentation and channel breakdowns

### Experimentation
- Control/treatment comparison on a synthetic onboarding A/B test
- Conversion lift, p-values, 95% confidence intervals
- Explicit statistical-significance interpretation per stage

### Business Analytics
- Segment and channel value analysis
- Transaction-level revenue / unit-economics style metrics
- Incentive-cost vs revenue profitability by acquisition channel

### Engineering
- FastAPI (10 endpoints), Streamlit dashboard
- Docker + docker-compose (API + PostgreSQL)
- pytest (31 tests), GitHub Actions CI with a PostgreSQL service container

## Architecture

```mermaid
flowchart TD
    A[Raw Data: job_postings.csv] --> B[Profiling + Quality Checks]
    B --> C[Anomaly Detection]
    B --> D[(PostgreSQL)]
    C --> D

    S[Synthetic Generator: users, funnel events, transactions] --> E[Product Analytics]
    E --> F[Funnel / Cohort Analysis]
    F --> G[Experimentation: A/B test]
    G --> H[Business Analysis]

    D --> I[Report + Dashboard + API]
    H --> I
```

The job-postings side (profiling → quality → anomaly detection →
PostgreSQL) and the synthetic product-analytics side (funnel → cohorts →
experimentation → business analysis) are two independent pipelines that
share the same statistics module and converge in the report, the
Streamlit dashboard, and the FastAPI API.

## Data Quality

Five measurable dimensions are implemented in `src/quality.py`:

| Dimension | Definition used here |
|---|---|
| Completeness | non-null values ÷ expected values, per column |
| Validity | values that satisfy a declared per-column format/type rule |
| Uniqueness | distinct values per column; duplicate-row rate overall |
| Consistency | values that satisfy a cross-field/domain rule (e.g. salary in a plausible range) |
| Timeliness | share of dated records inside a freshness window |

Running `python -m src.cli quality` against the original `job_postings.csv`
(10 rows, seeded with intentional nulls, a duplicate row, and a missing
value) reproducibly produces an overall score of **76.0 / 100**. This
score describes the quality of that one small demonstration dataset — it
is not a general claim about the pipeline or about any other dataset run
through it.

## Synthetic Product Data

**The fintech-style product-analytics dataset is synthetic and
reproducibly generated for demonstration purposes. It does not represent
Revolut data, Revolut customers, real transactions, or real business
results.**

`scripts/generate_synthetic_data.py` uses a fixed random seed
(`RANDOM_SEED = 42`) to generate:

- **5,000 synthetic users**, each with a signup date, country, acquisition
  channel, device, segment, and A/B test assignment
- A **5-stage sign-up funnel**: `signup → verification → activation →
  first_transaction → retained_day30`
- A **synthetic A/B experiment**: control (existing onboarding) vs
  treatment (simplified onboarding), assigned 50/50 at signup
- A **synthetic transactions table** for unit-economics-style analysis
  (transaction amount, illustrative revenue take, acquisition incentive
  cost)

See [`data/synthetic/README.md`](data/synthetic/README.md) for the exact
file-by-file schema.

## Experiment Example (synthetic)

One actual computed result from the current implementation
(`python -m src.cli experiment`):

> **Synthetic experiment result** — verification stage: control 71.37% vs
> treatment 77.60% (absolute difference **+6.23 percentage points**, 95%
> CI [+3.82%, +8.64%]), **p < 0.0001**.

This demonstrates how the experimentation module computes and reports
conversion lift and statistical significance on a controlled synthetic
dataset. It is not a real-world Revolut experiment result, and no
additional metrics beyond what the code computes are implied by it.

## Before / After

| Area | Original | Current |
|---|---|---|
| Data quality | Null % and duplicate-row checks | 5-dimensional quality framework with an overall score |
| Profiling | None | Full dataset profiler (types, missingness, distributions) |
| Statistics | None | Descriptive stats, confidence intervals, correlation, t-test, chi-square, two-proportion z-test |
| Anomaly detection | None | IQR + z-score, auditable per-record output |
| Product analytics | None | Funnel conversion, cohort retention, segment/channel breakdowns |
| Experimentation | None | A/B test evaluation with p-values and confidence intervals |
| Business analysis | None | Segment/channel value and incentive-profitability analysis |
| Database | Basic insert/select | Four typed tables, JSONB result storage, reusable persistence layer |
| API | 2 endpoints (`/run-audit`, `/results`) | 10 endpoints across quality, profiling, anomalies, funnel, experiment, business |
| Testing | None | 31 pytest tests |
| Dashboard | None | Streamlit dashboard (4 tabs) |
| Containerization | None | Dockerfile + docker-compose (API + PostgreSQL) |
| CI | None | GitHub Actions workflow with a PostgreSQL service container |

## Testing

31 pytest tests currently pass (`pytest tests/ -v`), covering:

- Data quality (completeness, validity, uniqueness, consistency)
- Profiling (numeric vs categorical inference, missingness)
- Statistics (descriptive stats, confidence intervals, correlation,
  t-test, chi-square, two-proportion z-test)
- Anomaly detection (IQR and z-score, on both a clean and an outlier-laden
  sample)
- Funnel analysis (monotonic stage counts, dimension breakdowns, cohorts)
- Experiment evaluation (uplift detection, missing-column handling)
- Business analysis (segment ranking, channel net revenue)

Beyond the automated suite, the following were manually verified during
development (not part of CI, but part of how this was built):

- The full pipeline (`python -m src.pipeline`) against a real local
  PostgreSQL 16 instance — quality, profiling, and anomaly results were
  confirmed present in their respective tables via `psql`.
- Every FastAPI endpoint via live `curl` requests against a running
  `uvicorn` server.
- The Streamlit dashboard booting headlessly and returning HTTP 200.

Test coverage has not been measured with a coverage tool, so no coverage
percentage is claimed.

## How to Run

```bash
# Clone
git clone https://github.com/leumaslarotrebor/data-audit-pipeline.git
cd data-audit-pipeline

# Virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure the database connection (optional — defaults to a local
# postgres:postgres@localhost:5432/audit_pipeline)
cp .env.example .env

# Generate the synthetic product datasets
python -m scripts.generate_synthetic_data

# Run the test suite
pytest tests/ -v

# Run the full ETL pipeline (quality + profiling + anomalies + product
# analytics + report). Add --no-db to skip PostgreSQL persistence.
python -m src.pipeline

# Or run individual stages via the CLI
python -m src.cli quality
python -m src.cli profile
python -m src.cli anomalies --column salary
python -m src.cli funnel
python -m src.cli experiment
python -m src.cli business

# Run the API
uvicorn api.main:app --reload

# Run the dashboard
streamlit run dashboard/app.py

# Or run API + PostgreSQL together with Docker
docker compose up --build
```

## Reproducibility

- All synthetic data generation uses a fixed seed
  (`RANDOM_SEED = 42` in `src/config.py`), so `python -m
  scripts.generate_synthetic_data` always produces byte-identical CSVs.
- All statistical tests and thresholds (`ALPHA = 0.05`) are declared once
  in `src/config.py` and used consistently across modules.
- The generated CSVs are committed under `data/synthetic/`, so the
  pipeline can be run and inspected without regenerating them first.
- `python -m src.pipeline` is idempotent at the analysis level: it always
  re-reads the same CSVs and re-derives the same numbers; only the
  PostgreSQL run history and the `run_at` timestamp change between runs.

## Project Structure

```
data-audit-pipeline/
├── data/
│   ├── raw/job_postings.csv        # original sample dataset
│   └── synthetic/                  # generated product-analytics data (see README there)
├── src/
│   ├── config.py                   # paths, DB URL, seed, alpha
│   ├── quality.py                  # 5-dimension data quality framework
│   ├── profiling.py                # dataset profiler
│   ├── statistics.py               # descriptive stats + hypothesis tests
│   ├── anomaly.py                  # IQR / z-score anomaly detection
│   ├── funnel.py                   # funnel, cohort, retention analysis
│   ├── experiment.py               # A/B test evaluation
│   ├── business.py                 # segment/channel business analysis
│   ├── db.py                       # PostgreSQL persistence layer
│   ├── pipeline.py                 # end-to-end ETL orchestration
│   ├── report.py                   # analytical report + chart generation
│   └── cli.py                      # command-line entry point
├── api/main.py                     # FastAPI application
├── dashboard/app.py                # Streamlit dashboard
├── scripts/generate_synthetic_data.py
├── tests/                          # 31 pytest tests
├── outputs/                        # generated report + charts (gitignored)
├── Dockerfile / docker-compose.yml
└── .github/workflows/ci.yml
```

## Relevance to Data Scientist & Analyst Roles

This project demonstrates, with working code rather than description
alone:

- Python and SQL used together across a real pipeline (pandas
  transformations, parameterised SQL against PostgreSQL)
- Building and orchestrating an ETL pipeline end to end
- Defining and measuring data quality along explicit dimensions, not just
  "is there a null"
- Statistical reasoning: choosing the right test for the question
  (Welch's t-test for unequal-variance means, chi-square for categorical
  association, a two-proportion z-test for conversion-rate comparisons),
  and reporting confidence intervals alongside point estimates
- Analysing a product funnel and identifying where and for whom drop-off
  concentrates
- Running and interpreting an A/B experiment, including the distinction
  between statistical and practical significance
- Turning transaction-level data into segment- and channel-level business
  questions (which segment is most valuable, which channel is profitable
  net of incentive cost)
- Communicating findings through a generated report, a dashboard, and an
  API, rather than leaving results in a notebook
- Engineering discipline: tests, containerisation, and CI around the
  analytical code

## Limitations

- The product-analytics dataset (users, funnel, transactions, experiment)
  is synthetic. It is designed to have realistic structure and signal,
  but it is not real user behaviour and none of its numbers should be
  read as a business result.
- There is no real production deployment or cloud infrastructure behind
  this project — it runs locally or via `docker compose` against a local
  PostgreSQL instance.
- The business-analytics module uses only first-transaction revenue and
  a simplified incentive-cost line item; it does not model lifetime
  value, full customer acquisition cost, or operational/fraud cost, and
  says so explicitly in its output (`incentive_profitability`'s
  `caveat` field).
- The onboarding A/B test is a single synthetic simulation, not a
  repeated or real experiment; its p-values demonstrate correct
  experiment analysis mechanics, not a validated real-world effect.
- Test coverage is exercised by 31 targeted tests, not measured with a
  coverage tool, and does not cover the FastAPI/Streamlit layers with
  automated tests (those were verified manually, as noted above).
