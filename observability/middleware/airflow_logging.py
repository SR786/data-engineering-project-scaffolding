"""
Injects Airflow task context (dag_id, run_id, task_id) into structured log records
so every log line emitted inside a task carries full pipeline context automatically.
"""
import logging
from typing import Any, MutableMapping, Optional, Tuple


class AirflowContextFilter(logging.Filter):
    """
    Logging filter that attaches Airflow task context fields to every log record.
    Add this filter to any logger used inside a DAG task.
    """

    def __init__(
        self,
        dag_id: str,
        run_id: str,
        task_id: str,
        environment: str = "dev",
    ) -> None:
        super().__init__()
        self.dag_id = dag_id
        self.run_id = run_id
        self.task_id = task_id
        self.environment = environment

    def filter(self, record: logging.LogRecord) -> bool:
        record.dag_id = self.dag_id
        record.run_id = self.run_id
        record.task_id = self.task_id
        record.environment = self.environment
        return True


def attach_airflow_context(logger: logging.Logger, context: dict[str, Any]) -> None:
    """
    Attach Airflow task context to an existing logger instance.

    Usage inside a PythonOperator callable:
        from observability.middleware.airflow_logging import attach_airflow_context
        from observability import get_logger

        def my_task(**context):
            log = get_logger("stellarmind.ingestion.shopify")
            attach_airflow_context(log, context)
            log.info("task started")
    """
    airflow_filter = AirflowContextFilter(
        dag_id=context.get("dag").dag_id if context.get("dag") else "",
        run_id=context.get("run_id", ""),
        task_id=context.get("task_instance").task_id if context.get("task_instance") else "",
        environment=context.get("var", {}).get("value", {}).get("ENV", "dev"),
    )
    logger.addFilter(airflow_filter)
