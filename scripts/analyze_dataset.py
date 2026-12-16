import pandas as pd

df = pd.read_csv("/data/dirty_store_transactions.csv")

print("\n=== DATASET SHAPE ===")
print(df.shape)

print("\n=== COLUMN NAMES ===")
print(df.columns.tolist())

print("\n=== DATA TYPES ===")
print(df.dtypes)

print("\n=== FIRST 10 ROWS ===")
print(df.head(10).to_string())

print("\n=== MISSING VALUES ===")
print(df.isna().sum())

print("\n=== DUPLICATE ROWS ===")
print(df.duplicated().sum())

print("\n=== UNIQUE VALUE COUNTS ===")
print(df.nunique())

print("\n=== STORE LOCATIONS ===")
print(df["STORE_LOCATION"].value_counts().to_string())

print("\n=== PRODUCT CATEGORIES ===")
print(df["PRODUCT_CATEGORY"].value_counts().to_string())

print("\n=== PRODUCT ID SAMPLES ===")
print(df["PRODUCT_ID"].head(30).to_string())

print("\n=== PRICE COLUMN SAMPLES ===")
print(df[["MRP", "CP", "DISCOUNT", "SP"]].head(20).to_string())

print("\n=== DATE SAMPLES ===")
print(df["Date"].head(20).to_string())

print("\n=== ANALYSIS COMPLETED ===")