# Data Quality Audit Pipeline

A backend data engineering project that ingests a dataset, runs automated data quality checks, stores audit results in PostgreSQL, and exposes a REST API via FastAPI.

## What it does

- Detects null values per column (as %)
- Identifies duplicate rows
- Stores audit results in PostgreSQL with timestamps
- Exposes API endpoints to trigger audits and fetch results

## Tech Stack

Python · pandas · PostgreSQL · FastAPI · SQLAlchemy · uvicorn

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/run-audit` | Runs data quality audit and stores results |
| GET | `/results` | Fetches last 20 audit results from PostgreSQL |

## Project Structure
data-audit-pipeline/
├── data.csv       # Sample dataset with intentional quality issues
├── explore.py     # Load and explore raw data
├── audit.py       # Data quality check functions
├── store.py       # Save audit results to PostgreSQL
├── main.py        # FastAPI application
└── db.py          # Database connection

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

## Sample API Response

```json
{
  "status": "audit complete",
  "rows_scanned": 10,
  "duplicate_rows": 1,
  "null_summary": {
    "job_title": 10.0,
    "location": 20.0,
    "salary": 10.0
  }
}
```
