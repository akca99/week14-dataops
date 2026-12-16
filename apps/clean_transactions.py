import pandas as pd


def clean_transactions(df):
    df = df.copy()

    print(f"Input row count: {len(df)}")

    # Standardize column names
    df.columns = df.columns.str.strip().str.lower()

    # Clean text columns
    text_columns = [
        "store_id",
        "store_location",
        "product_category",
        "product_id",
    ]

    for column in text_columns:
        df[column] = df[column].astype("string").str.strip()

    # Remove unwanted characters from store locations
    df["store_location"] = (
        df["store_location"]
        .str.replace(r"[^a-zA-Z\s]", "", regex=True)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
        .str.title()
    )

    # Clean store and product identifiers
    for column in ["store_id", "product_id"]:
        df[column] = (
            df[column]
            .str.replace(r"[^a-zA-Z0-9]", "", regex=True)
            .str.upper()
        )

    # Standardize product categories
    df["product_category"] = (
        df["product_category"].str.title()
    )

    # Convert currency columns to numeric values
    price_columns = ["mrp", "cp", "discount", "sp"]

    for column in price_columns:
        df[column] = pd.to_numeric(
            df[column]
            .astype("string")
            .str.replace("$", "", regex=False)
            .str.replace(",", "", regex=False)
            .str.strip(),
            errors="coerce",
        ).round(2)

    # Convert date column
    df["date"] = pd.to_datetime(
        df["date"],
        format="%Y-%m-%d",
        errors="coerce",
    ).dt.date

    # Replace empty text values with missing values
    df = df.replace(r"^\s*$", pd.NA, regex=True)

    # Remove missing values
    before = len(df)
    df = df.dropna()
    print(f"Missing/invalid rows removed: {before - len(df)}")

    # Remove invalid prices
    before = len(df)

    df = df[
        (df["mrp"] > 0)
        & (df["cp"] >= 0)
        & (df["discount"] >= 0)
        & (df["sp"] >= 0)
        & (df["discount"] <= df["mrp"])
    ]

    print(f"Invalid price rows removed: {before - len(df)}")

    # Validate selling price
    before = len(df)

    df = df[
        (
            df["mrp"] - df["discount"] - df["sp"]
        ).abs() < 0.01
    ]

    print(f"Inconsistent price rows removed: {before - len(df)}")

    # Remove duplicate records after standardization
    before = len(df)
    df = df.drop_duplicates().reset_index(drop=True)

    print(f"Duplicate rows removed: {before - len(df)}")
    print(f"Output row count: {len(df)}")

    return df


if __name__ == "__main__":
    raw_df = pd.read_csv(
        "/data/dirty_store_transactions.csv",
        dtype="string",
    )

    clean_df = clean_transactions(raw_df)

    print("\n=== CLEAN DATA SAMPLE ===")
    print(clean_df.head(10).to_string(index=False))

    print("\n=== DATA TYPES ===")
    print(clean_df.dtypes)

    print("\n=== MISSING VALUES ===")
    print(clean_df.isna().sum())

    print("\n=== DUPLICATE ROWS ===")
    print(clean_df.duplicated().sum())

    print("\n=== STORE LOCATIONS ===")
    print(clean_df["store_location"].value_counts())

    print("\n=== FINAL DATASET SHAPE ===")
    print(clean_df.shape)

    print("\n=== CLEANING COMPLETED ===")