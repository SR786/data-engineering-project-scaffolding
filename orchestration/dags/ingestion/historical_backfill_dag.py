"""
One-time / manually triggered DAG for 6-month historical backfill.
Trigger via Airflow UI with optional DagRun conf:
  {"source": "shopify", "entity": "orders", "start_date": "2025-09-01", "end_date": "2026-03-01"}
Or triggers all sources if no conf is provided.
"""
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

from ingestion.backfill.backfill_runner import run_backfill
from ingestion.backfill.date_chunker import daily_chunks

DEFAULT_ARGS = {
    "owner": "data-engineering",
    "retries": 1,
    "retry_delay": timedelta(minutes=10),
    "email_on_failure": False,
}

BACKFILL_START = "2025-09-01"
BACKFILL_END = "2026-03-01"

ALL_SOURCES = {
    "shopify": ["orders", "products", "customers", "inventory"],
    "vinculum": ["orders", "returns", "inventory"],
    "ecom_express": ["shipments", "manifests", "ndr"],
}


def _run_backfill_task(source: str, entity: str, **context) -> None:
    conf = context["dag_run"].conf or {}
    start_date = datetime.strptime(conf.get("start_date", BACKFILL_START), "%Y-%m-%d").date()
    end_date = datetime.strptime(conf.get("end_date", BACKFILL_END), "%Y-%m-%d").date()
    run_backfill(
        source=source,
        entity=entity,
        start_date=start_date,
        end_date=end_date,
        dry_run=conf.get("dry_run", False),
    )


with DAG(
    dag_id="historical_backfill_dag",
    description="One-time 6-month historical backfill across all sources",
    default_args=DEFAULT_ARGS,
    schedule=None,                      # manual trigger only
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["backfill", "historical"],
) as dag:

    for source, entities in ALL_SOURCES.items():
        for entity in entities:
            PythonOperator(
                task_id=f"backfill_{source}_{entity}",
                python_callable=_run_backfill_task,
                op_kwargs={"source": source, "entity": entity},
            )
