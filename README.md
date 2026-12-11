# End-to-End Data Pipeline: dbt + Airflow + DuckDB (BigQuery-ready)

A complete, runnable batch data pipeline for a small retail business. Raw
source extracts are ingested into a **DuckDB** warehouse with Python,
modelled into a **star schema** with **dbt**, tested with dbt's built-in
data tests, and orchestrated on a daily schedule with **Apache Airflow**.
Everything runs locally with **Docker Compose** — and the same dbt project
can be pointed at **Google BigQuery** by changing only the dbt profile.

## Architecture

```mermaid
flowchart LR
    A[Source CSV extracts<br/>customers / products / orders] -->|ingestion/ingest.py<br/>Python + DuckDB| B[(DuckDB warehouse<br/>raw schema)]
    B -->|dbt source| C[dbt staging<br/>stg_orders, stg_customers, stg_products]
    C --> D[dbt intermediate<br/>int_orders_enriched]
    D --> E[dbt marts - star schema<br/>fact_orders, dim_customer,<br/>dim_product, dim_date]
    C --> T[dbt tests<br/>unique / not_null /<br/>relationships / accepted_values]
    D --> T
    E --> T
    F[Apache Airflow DAG<br/>daily schedule] -.->|runs| A
    F -.->|runs| C
    F -.->|runs| T
```

**Layers**

| Layer | Contents | Purpose |
|---|---|---|
| `raw` | `raw_customers`, `raw_products`, `raw_orders` | Faithful copy of the source extracts |
| `staging` | `stg_orders`, `stg_customers`, `stg_products` | Type casting, trimming, normalising, derived `line_total` |
| `intermediate` | `int_orders_enriched` | Orders conformed with customer + product attributes |
| `marts` | `fact_orders`, `dim_customer`, `dim_product`, `dim_date` | Star schema ready for BI tools |

## Project layout

```
de-end-to-end-pipeline/
├── ingestion/
│   ├── generate_seed_data.py   # deterministic synthetic source data (stdlib only)
│   └── ingest.py               # CSV -> DuckDB raw tables (idempotent full refresh)
├── dbt_project/
│   ├── dbt_project.yml
│   ├── profiles.yml            # dev = DuckDB, bigquery = BigQuery target
│   └── models/
│       ├── staging/            # sources.yml, stg_*.sql, schema.yml (tests + docs)
│       ├── intermediate/       # int_orders_enriched.sql
│       └── marts/              # fact_orders, dim_customer, dim_product, dim_date
├── dags/
│   └── pipeline_dag.py         # Airflow DAG: ingest -> dbt run -> dbt test
├── docker-compose.yml          # Airflow (LocalExecutor) with the project mounted
├── Dockerfile                  # Airflow image + dbt-duckdb / duckdb installed
└── requirements.txt
```

## Run it locally (no Docker)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1. Generate the sample source data (deterministic, offline)
python ingestion/generate_seed_data.py
#    wrote     250 rows -> data/source/customers.csv
#    wrote      30 rows -> data/source/products.csv
#    wrote   6,000 rows -> data/source/orders.csv

# 2. Ingest the CSVs into the DuckDB warehouse (raw schema)
python ingestion/ingest.py
#    loaded     250 rows -> raw.raw_customers
#    loaded      30 rows -> raw.raw_products
#    loaded   6,000 rows -> raw.raw_orders

# 3. Build and test the warehouse with dbt
cd dbt_project
dbt run  --profiles-dir .
dbt test --profiles-dir .
```

Query the result:

```bash
python -c "
import duckdb
con = duckdb.connect('data/warehouse.duckdb')
print(con.execute('''
    select d.year, d.month_name, round(sum(f.line_total), 2) as revenue
    from analytics_marts.fact_orders f
    join analytics_marts.dim_date d using (date_key)
    where f.status = 'completed'
    group by 1, 2 order by 1, 2 limit 5
''').fetchall())
"
```

## Run it with Airflow + Docker

```bash
docker compose up --build airflow-init   # one-time: init DB + admin user (admin/admin)
docker compose up -d                       # scheduler + webserver
# open http://localhost:8080, enable the `retail_end_to_end_pipeline` DAG
```

The DAG runs daily: **generate seed data → ingest → dbt run → dbt test**.
Any dbt test failure fails the DAG run, so bad data never silently reaches
the marts.

## Sample dbt output

Verified on the seeded data with dbt Core 1.12 / dbt-duckdb 1.11:

```
$ dbt run --profiles-dir .
Finished running 4 table models, 4 view models in 0 hours 0 minutes and 8.61 seconds.
Completed successfully
Done. PASS=8 WARN=0 ERROR=0 SKIP=0 TOTAL=8

$ dbt test --profiles-dir .
Finished running 41 data tests in 0 hours 0 minutes and 10.58 seconds.
Completed successfully
Done. PASS=41 WARN=0 ERROR=0 SKIP=0 TOTAL=41
```

The marts land with 6,000 rows in `fact_orders` and 1,461 rows in
`dim_date` (2023–2026). Try breaking a status value in the orders CSV and
re-running: the `accepted_values` test catches it and `dbt test` fails —
exactly what the Airflow DAG relies on to stop bad data reaching the marts.

## Running the same project on BigQuery

The models use portable SQL and a warehouse-agnostic star schema, so moving
from DuckDB to BigQuery is a profile change, not a rewrite:

1. `pip install dbt-bigquery` and set `GOOGLE_APPLICATION_CREDENTIALS`.
2. In `dbt_project/profiles.yml`, fill in your GCP project id under the
   `bigquery` output (already stubbed in the file).
3. Load the raw tables into a BigQuery dataset named `raw` (e.g. with
   `bq load`), keeping the table names `raw_customers`, `raw_products`,
   `raw_orders`.
4. Run `dbt run --target bigquery && dbt test --target bigquery`.

One known portability note: `dim_date` builds its calendar spine with
DuckDB's `generate_series`. On BigQuery the equivalent is
`unnest(generate_date_array('2023-01-01', '2026-12-31'))` — a one-line
change isolated to that model.

## What each tool does

- **Python + DuckDB (ingestion)** — extracts/loads: reads the source CSVs
  and lands them, untransformed, in the warehouse `raw` schema. DuckDB is
  an embedded analytical database, ideal for local development; the load is
  a full refresh, so re-runs are idempotent.
- **dbt (transformation + testing)** — all SQL transformations live in dbt
  models organised by layer; dbt builds the dependency graph, materialises
  staging as views and marts as tables, and runs the data-quality tests
  declared in `schema.yml` (unique, not_null, relationships,
  accepted_values, plus a singular SQL test).
- **Apache Airflow (orchestration)** — the DAG schedules the whole flow
  daily and sequences ingest → build → test with retries, so failures are
  visible in one place.
- **Docker Compose** — packages Airflow and its dependencies so the whole
  stack starts with two commands on any machine.

## What I learned / Skills

- **dbt**: project structure, sources, refs, layered modelling
  (staging → intermediate → marts), materialisations, schema documentation,
  generic tests (unique, not_null, relationships, accepted_values) and
  singular tests, profiles/targets.
- **Data modelling**: star schema design, fact/dimension grain, surrogate
  date keys, conformed dimensions.
- **Python**: ETL/ELT ingestion scripting, DuckDB, idempotent loads,
  deterministic synthetic data generation.
- **Apache Airflow**: DAG authoring, BashOperator task dependencies,
  scheduling, retries.
- **Docker / Docker Compose**: containerised data tooling, custom images,
  volume mounts, service initialisation.
- **Cloud warehouses**: designing warehouse-portable SQL and retargeting a
  dbt project from DuckDB to **Google BigQuery**.
- **SQL**: joins, CTEs, window-ready star-schema queries, data-quality
  thinking.

## Notes

- All data in this project is synthetic and generated locally; no external
  services or real customer data are involved.
- `data/` (CSV extracts and the DuckDB file) is git-ignored and recreated
  by the commands above.
