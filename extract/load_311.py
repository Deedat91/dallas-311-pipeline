"""
load_311.py
Extracts Dallas 311 service requests from the Dallas Open Data API
and loads them into Snowflake (DALLAS_311.RAW.SERVICE_REQUESTS).

Usage:
    python extract/load_311.py              # full load
    python extract/load_311.py --test       # load only 5,000 rows to test the connection
"""

import io
import os
import sys
import time
from datetime import datetime, timezone

import pandas as pd
import requests
import snowflake.connector
from dotenv import load_dotenv
from snowflake.connector.pandas_tools import write_pandas

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
load_dotenv()

API_URL = os.environ["DALLAS_311_API_URL"]   # e.g. https://www.dallasopendata.com/resource/xxxx-xxxx.csv
PAGE_SIZE = 50_000
TEST_MODE = "--test" in sys.argv
TEST_ROWS = 5_000
TARGET_TABLE = "SERVICE_REQUESTS"


def get_snowflake_connection():
    # Log in with a key file (key-pair authentication) instead of a password
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        private_key_file=os.path.expanduser(os.environ["SNOWFLAKE_PRIVATE_KEY_FILE"]),
        role=os.environ.get("SNOWFLAKE_ROLE", "PIPELINE_ROLE"),
        warehouse=os.environ.get("SNOWFLAKE_WAREHOUSE", "DALLAS_WH"),
        database=os.environ.get("SNOWFLAKE_DATABASE", "DALLAS_311"),
        schema=os.environ.get("SNOWFLAKE_SCHEMA", "RAW"),
    )


# ---------------------------------------------------------------------------
# Extract
# ---------------------------------------------------------------------------
def fetch_page(offset: int, limit: int) -> pd.DataFrame:
    """Fetch one page of records from the API as a DataFrame (all columns as text)."""
    params = {"$limit": limit, "$offset": offset, "$order": ":id"}

    for attempt in range(1, 4):  # retry up to 3 times
        try:
            resp = requests.get(API_URL, params=params, timeout=120)
            resp.raise_for_status()
            return pd.read_csv(io.StringIO(resp.text), dtype=str)
        except requests.RequestException as e:
            print(f"  Request failed (attempt {attempt}/3): {e}")
            time.sleep(5 * attempt)

    raise RuntimeError(f"Could not fetch page at offset {offset}")


# ---------------------------------------------------------------------------
# Load
# ---------------------------------------------------------------------------
def clean_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Make column names Snowflake-friendly: UPPER_SNAKE_CASE."""
    df.columns = (
        df.columns.str.strip()
        .str.replace(r"[^0-9a-zA-Z]+", "_", regex=True)
        .str.strip("_")
        .str.upper()
    )
    return df


def main():
    start = time.time()
    loaded_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    conn = get_snowflake_connection()
    cur = conn.cursor()

    # Full refresh: clear the raw table if it exists
    cur.execute(f"DROP TABLE IF EXISTS {TARGET_TABLE}")
    print(f"Loading into {conn.database}.{conn.schema}.{TARGET_TABLE}")

    offset, total = 0, 0
    page_size = min(PAGE_SIZE, TEST_ROWS) if TEST_MODE else PAGE_SIZE

    while True:
        print(f"Fetching rows {offset:,} - {offset + page_size:,} ...")
        df = fetch_page(offset, page_size)
        if df.empty:
            break

        df = clean_columns(df)
        df["_LOADED_AT"] = loaded_at

        success, _, nrows, _ = write_pandas(
            conn,
            df,
            TARGET_TABLE,
            auto_create_table=True,   # creates the table on the first page
            quote_identifiers=False,
        )
        if not success:
            raise RuntimeError("write_pandas failed")

        total += nrows
        offset += page_size
        print(f"  Loaded {nrows:,} rows (total: {total:,})")

        if TEST_MODE or len(df) < page_size:
            break

    cur.close()
    conn.close()
    print(f"Done. {total:,} rows loaded in {time.time() - start:.0f}s")


if __name__ == "__main__":
    main()