import pandas as pd

df = pd.read_csv("data.csv")

print("Shape:", df.shape)
print("\nFirst 5 rows:")
print(df.head())
print("\nColumn info:")
print(df.info())
print("\nBasic stats:")
print(df.describe())