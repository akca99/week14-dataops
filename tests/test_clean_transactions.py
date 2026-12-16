import sys
from pathlib import Path

import pandas as pd

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "apps")
)

from clean_transactions import clean_transactions


def make_dataframe():
    return pd.DataFrame({
        "STORE_ID": ["ST001", "ST001"],
        "STORE_LOCATION": ["Miami!!", "Miami!!"],
        "PRODUCT_CATEGORY": ["Electronics", "Electronics"],
        "PRODUCT_ID": ["P001", "P001"],
        "MRP": ["100.00", "100.00"],
        "CP": ["70.00", "70.00"],
        "DISCOUNT": ["10.00", "10.00"],
        "SP": ["90.00", "90.00"],
        "DATE": ["2019-11-26", "2019-11-26"],
    })


def test_remove_duplicates():
    result = clean_transactions(make_dataframe())

    assert len(result) == 1
    assert result.duplicated().sum() == 0


def test_normalize_location():
    result = clean_transactions(make_dataframe())

    assert result.iloc[0]["store_location"] == "Miami"


def test_remove_missing_values():
    df = make_dataframe().iloc[:1].copy()
    df.loc[df.index[0], "STORE_ID"] = None

    result = clean_transactions(df)

    assert result.empty


def test_invalid_price():
    df = make_dataframe().iloc[:1].copy()
    df.loc[df.index[0], "MRP"] = "-100"

    result = clean_transactions(df)

    assert result.empty


def test_inconsistent_price():
    df = make_dataframe().iloc[:1].copy()
    df.loc[df.index[0], "SP"] = "50"

    result = clean_transactions(df)

    assert result.empty


def test_numeric_conversion():
    result = clean_transactions(make_dataframe())

    assert result.iloc[0]["mrp"] == 100.0
    assert result.iloc[0]["discount"] == 10.0
    assert result.iloc[0]["sp"] == 90.0


def test_no_missing_values():
    result = clean_transactions(make_dataframe())

    assert result.isna().sum().sum() == 0