from sqlalchemy import create_engine, text

engine = create_engine("postgresql+psycopg2://localhost/audit_pipeline")

try:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
        print("Connected to PostgreSQL successfully")
except Exception as e:
    print("Connection failed:", e)