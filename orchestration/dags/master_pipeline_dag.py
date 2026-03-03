"""
Master pipeline DAG — orchestrates full end-to-end run:
  1. Parallel ingestion across all sources
  2. S3 partition sensor gate
  3. Sequential dbt layers: staging → intermediate → marts
"""
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.task_group import TaskGroup

from orchestration.plugins.operators.dbt_operator import run_dbt
from orchestration.plugins.operators.ingestion_operator import run_ingestion_task
from orchestration.plugins.sensors.s3_partition_sensor import wait_for_s3_partition

DEFAULT_ARGS = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "email_on_failure": False,
}

SOURCE_ENTITIES = {
    "shopify": ["orders", "products", "customers", "inventory"],
    "vinculum": ["orders", "returns", "inventory"],
    "ecom_express": ["shipments", "manifests", "ndr"],
}

with DAG(
    dag_id="master_pipeline_dag",
    description="End-to-end pipeline: ingestion → validation → dbt staging → intermediate → marts",
    default_args=DEFAULT_ARGS,
    schedule="0 3 * * *",             # 03:00 UTC — after all ingestion sources have landed
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["master", "pipeline"],
) as dag:

    # ── 1. Parallel ingestion across all sources ──────────────────────────────
    ingestion_tasks = []
    with TaskGroup("ingestion") as ingestion_group:
        for source, entities in SOURCE_ENTITIES.items():
            with TaskGroup(f"ingestion_{source}"):
                for entity in entities:
                    task = PythonOperator(
                        task_id=f"extract_{entity}",
                        python_callable=run_ingestion_task,
                        op_kwargs={"source": source, "entity": entity},
                    )
                    ingestion_tasks.append(task)

    # ── 2. S3 partition sensor — gate before dbt ─────────────────────────────
    s3_ready = PythonOperator(
        task_id="wait_for_s3_partitions",
        python_callable=wait_for_s3_partition,
        op_kwargs={"sources": list(SOURCE_ENTITIES.keys())},
    )

    # ── 3. dbt staging ───────────────────────────────────────────────────────
    dbt_staging = PythonOperator(
        task_id="dbt_run_staging",
        python_callable=run_dbt,
        op_kwargs={"command": "run", "select": "tag:staging"},
    )

    dbt_test_staging = PythonOperator(
        task_id="dbt_test_staging",
        python_callable=run_dbt,
        op_kwargs={"command": "test", "select": "tag:staging"},
    )

    # ── 4. dbt intermediate ───────────────────────────────────────────────────
    dbt_intermediate = PythonOperator(
        task_id="dbt_run_intermediate",
        python_callable=run_dbt,
        op_kwargs={"command": "run", "select": "tag:intermediate"},
    )

    # ── 5. dbt marts ─────────────────────────────────────────────────────────
    dbt_marts = PythonOperator(
        task_id="dbt_run_marts",
        python_callable=run_dbt,
        op_kwargs={"command": "run", "select": "tag:marts"},
    )

    dbt_test_marts = PythonOperator(
        task_id="dbt_test_marts",
        python_callable=run_dbt,
        op_kwargs={"command": "test", "select": "tag:marts"},
    )

    # ── Pipeline order ────────────────────────────────────────────────────────
    ingestion_group >> s3_ready >> dbt_staging >> dbt_test_staging >> dbt_intermediate >> dbt_marts >> dbt_test_marts
