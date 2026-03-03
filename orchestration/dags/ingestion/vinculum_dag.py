from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

from orchestration.plugins.operators.ingestion_operator import run_ingestion_task

DEFAULT_ARGS = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "email_on_failure": False,
}

with DAG(
    dag_id="vinculum_ingestion_dag",
    description="Daily incremental ingestion from Vinculum OMS → S3",
    default_args=DEFAULT_ARGS,
    schedule="0 2 * * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["ingestion", "vinculum"],
) as dag:

    for entity in ["orders", "returns", "inventory"]:
        PythonOperator(
            task_id=f"extract_{entity}",
            python_callable=run_ingestion_task,
            op_kwargs={"source": "vinculum", "entity": entity},
        )
