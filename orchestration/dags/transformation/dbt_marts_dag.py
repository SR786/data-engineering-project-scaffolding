from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

from orchestration.plugins.operators.dbt_operator import run_dbt

DEFAULT_ARGS = {
    "owner": "data-engineering",
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
    "email_on_failure": False,
}

with DAG(
    dag_id="dbt_marts_dag",
    description="dbt run for marts layer — Sales Data Mart",
    default_args=DEFAULT_ARGS,
    schedule=None,
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["dbt", "marts"],
) as dag:

    dbt_run = PythonOperator(
        task_id="dbt_run_marts",
        python_callable=run_dbt,
        op_kwargs={"command": "run", "select": "tag:marts"},
    )

    dbt_test = PythonOperator(
        task_id="dbt_test_marts",
        python_callable=run_dbt,
        op_kwargs={"command": "test", "select": "tag:marts"},
    )

    dbt_run >> dbt_test
