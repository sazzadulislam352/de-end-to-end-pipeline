"""Retail end-to-end pipeline DAG.

Daily schedule:
    generate_seed_data  ->  ingest_raw  ->  dbt_run  ->  dbt_test

The project directory is mounted into the Airflow containers at
``/opt/airflow/project`` (see docker-compose.yml). Paths below are written
against that mount point; override with the PROJECT_DIR environment
variable when running Airflow outside Docker.
"""

from __future__ import annotations

import os
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator

PROJECT_DIR = os.environ.get("PROJECT_DIR", "/opt/airflow/project")
DBT_DIR = f"{PROJECT_DIR}/dbt_project"

default_args = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="retail_end_to_end_pipeline",
    description="Ingest retail source data into DuckDB, build the dbt star schema, run dbt tests.",
    default_args=default_args,
    start_date=datetime(2024, 1, 1),
    schedule_interval="@daily",
    catchup=False,
    tags=["dbt", "duckdb", "elt"],
) as dag:

    generate_seed_data = BashOperator(
        task_id="generate_seed_data",
        bash_command=f"python {PROJECT_DIR}/ingestion/generate_seed_data.py",
    )

    ingest_raw = BashOperator(
        task_id="ingest_raw",
        bash_command=f"python {PROJECT_DIR}/ingestion/ingest.py",
    )

    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=f"cd {DBT_DIR} && dbt run --profiles-dir .",
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=f"cd {DBT_DIR} && dbt test --profiles-dir .",
    )

    generate_seed_data >> ingest_raw >> dbt_run >> dbt_test
