from fastapi import FastAPI
from sqlalchemy import create_engine, text
import pandas as pd
from datetime import datetime

app = FastAPI()
engine = create_engine("postgresql+psycopg2://localhost/audit_pipeline")

@app.post("/run-audit")
def run_audit():
    df = pd.read_csv("data.csv")
    null_pct = (df.isnull().sum() / len(df)) * 100
    duplicates = int(df.duplicated().sum())
    run_at = datetime.now()

    with engine.connect() as conn:
        for col, pct in null_pct.items():
            conn.execute(text("""
                INSERT INTO audit_results (column_name, null_pct, run_at)
                VALUES (:col, :pct, :run_at)
            """), {"col": col, "pct": round(pct, 1), "run_at": run_at})
        conn.commit()

    return {
        "status": "audit complete",
        "rows_scanned": len(df),
        "duplicate_rows": duplicates,
        "run_at": str(run_at),
        "null_summary": null_pct.round(1).to_dict()
    }
@app.get("/results")
def get_results():
    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT column_name, null_pct, run_at
            FROM audit_results
            ORDER BY run_at DESC
            LIMIT 20
        """))
        rows = [{"column": r[0], "null_pct": r[1], "run_at": str(r[2])} for r in result]
    return {"total_records": len(rows), "results": rows}