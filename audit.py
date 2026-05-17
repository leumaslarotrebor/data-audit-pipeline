import pandas as pd

df = pd.read_csv("data.csv")

def check_nulls(df):
    null_pct = (df.isnull().sum() / len(df)) * 100
    print("Null % per column:")
    print(null_pct.round(1))

def check_duplicates(df):
    dupes = df.duplicated().sum()
    print(f"\nDuplicate rows: {dupes}")

def check_types(df):
    print("\nColumn data types:")
    print(df.dtypes)

check_nulls(df)
check_duplicates(df)
check_types(df)