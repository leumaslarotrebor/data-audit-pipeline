import pandas as pd
from sqlalchemy import create_engine, text
from datetime import datetime

engine = create_engine("postgresql+psycopg2://localhost/audit_pipeline")

with engine.connect() as conn:
    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS audit_results (
            id SERIAL PRIMARY KEY,
            column_name VARCHAR(100),
            null_pct FLOAT,
            run_at TIMESTAMP
        )
    """))
    conn.commit()

df = pd.read_csv("data.csv")
null_pct = (df.isnull().sum() / len(df)) * 100
run_at = datetime.now()

with engine.connect() as conn:
    for col, pct in null_pct.items():
        conn.execute(text("""
            INSERT INTO audit_results (column_name, null_pct, run_at)
            VALUES (:col, :pct, :run_at)
        """), {"col": col, "pct": round(pct, 1), "run_at": run_at})
    conn.commit()

print("Audit results saved to PostgreSQL")