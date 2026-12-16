import os
import io
import logging

import boto3
import pandas as pd

from botocore.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.types import Text, Numeric, Date

from clean_transactions import clean_transactions


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


def extract():
    logger.info("EXTRACT STARTED")

    s3 = boto3.client(
        "s3",
        endpoint_url=os.environ["S3_ENDPOINT_URL"],
        config=Config(
            s3={"addressing_style": "path"}
        ),
    )

    response = s3.get_object(
        Bucket=os.environ["S3_BUCKET"],
        Key=os.environ["S3_OBJECT_KEY"],
    )

    with response["Body"] as body:
        df = pd.read_csv(
            io.BytesIO(body.read()),
            dtype="string",
        )

    logger.info("Extracted rows: %s", len(df))

    return df


def transform(df):
    logger.info("TRANSFORM STARTED")

    clean_df = clean_transactions(df)

    if clean_df.empty:
        raise ValueError("Clean dataset is empty")

    if clean_df.isna().any().any():
        raise ValueError("Missing values detected")

    if clean_df.duplicated().any():
        raise ValueError("Duplicate records detected")

    logger.info("Transformed rows: %s", len(clean_df))

    return clean_df


def load(df):
    logger.info("LOAD STARTED")

    url = URL.create(
        drivername="postgresql+psycopg2",
        username=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        host=os.environ["POSTGRES_HOST"],
        port=int(os.environ["POSTGRES_PORT"]),
        database=os.environ["POSTGRES_DB"],
    )

    engine = create_engine(url)

    column_types = {
        "store_id": Text(),
        "store_location": Text(),
        "product_category": Text(),
        "product_id": Text(),
        "mrp": Numeric(12, 2),
        "cp": Numeric(12, 2),
        "discount": Numeric(12, 2),
        "sp": Numeric(12, 2),
        "date": Date(),
    }

    try:
        with engine.begin() as conn:

            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS
                public.clean_data_transactions (
                    store_id TEXT NOT NULL,
                    store_location TEXT NOT NULL,
                    product_category TEXT NOT NULL,
                    product_id TEXT NOT NULL,
                    mrp NUMERIC(12,2) NOT NULL,
                    cp NUMERIC(12,2) NOT NULL,
                    discount NUMERIC(12,2) NOT NULL,
                    sp NUMERIC(12,2) NOT NULL,
                    date DATE NOT NULL
                )
            """))

            conn.execute(text("""
                TRUNCATE TABLE
                public.clean_data_transactions
            """))

            df.to_sql(
                name="clean_data_transactions",
                con=conn,
                schema="public",
                if_exists="append",
                index=False,
                dtype=column_types,
                chunksize=1000,
                method="multi",
            )

            row_count = conn.execute(text("""
                SELECT COUNT(*)
                FROM public.clean_data_transactions
            """)).scalar_one()

            if row_count != len(df):
                raise ValueError("Row count mismatch")

        logger.info("Loaded rows: %s", row_count)
        logger.info("FULL LOAD SUCCESS")

    finally:
        engine.dispose()


def main():
    logger.info("ETL PIPELINE STARTED")

    raw_df = extract()
    clean_df = transform(raw_df)
    load(clean_df)

    logger.info("ETL PIPELINE COMPLETED SUCCESSFULLY")


if __name__ == "__main__":
    main()