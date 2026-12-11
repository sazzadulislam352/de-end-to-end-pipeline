"""Load the source CSV files into the DuckDB warehouse as raw tables.

Creates (or fully refreshes) three tables in the ``raw`` schema of
``data/warehouse.duckdb``:

    raw.raw_customers   <- data/source/customers.csv
    raw.raw_products    <- data/source/products.csv
    raw.raw_orders      <- data/source/orders.csv

The load is a full refresh (DROP + CREATE) so the script is idempotent and
safe to re-run from Airflow every day. Run ``generate_seed_data.py`` first.

    python ingestion/ingest.py
"""

from __future__ import annotations

from pathlib import Path

import duckdb

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = PROJECT_ROOT / "data" / "source"
WAREHOUSE_PATH = PROJECT_ROOT / "data" / "warehouse.duckdb"

TABLES = {
    "raw_customers": "customers.csv",
    "raw_products": "products.csv",
    "raw_orders": "orders.csv",
}


def main() -> None:
    missing = [f for f in TABLES.values() if not (SOURCE_DIR / f).exists()]
    if missing:
        raise SystemExit(
            f"Missing source files: {missing}. "
            "Run `python ingestion/generate_seed_data.py` first."
        )

    WAREHOUSE_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(WAREHOUSE_PATH))
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")

    for table, filename in TABLES.items():
        csv_path = (SOURCE_DIR / filename).as_posix()
        con.execute(f"DROP TABLE IF EXISTS raw.{table}")
        con.execute(
            f"CREATE TABLE raw.{table} AS "
            f"SELECT * FROM read_csv_auto('{csv_path}', header = true)"
        )
        count = con.execute(f"SELECT count(*) FROM raw.{table}").fetchone()[0]
        print(f"loaded {count:>7,} rows -> raw.{table}")

    con.close()
    print(f"warehouse ready: {WAREHOUSE_PATH.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
