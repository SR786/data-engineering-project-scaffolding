"""
Callable used by PythonOperator tasks for dbt DAGs.
Runs dbt CLI commands inside the container via subprocess and emits pipeline events.
"""
import os
import subprocess
from typing import Optional

from observability.event_emitter import emit_event
from observability.events import EventPayload, PipelineEvent
from observability.logger import get_logger

logger = get_logger("stellarmind.orchestration.dbt_operator")

DBT_PROJECT_DIR = os.getenv("DBT_PROFILES_DIR", "/opt/airflow/transformation")


def run_dbt(
    command: str,
    select: Optional[str] = None,
    exclude: Optional[str] = None,
    **context,
) -> None:
    """
    Executes a dbt CLI command (run / test / compile / snapshot).
    Raises CalledProcessError on failure, which Airflow treats as task failure.
    """
    target = os.getenv("DBT_TARGET", "dev")
    dbt_cmd = [
        "dbt", command,
        "--project-dir", DBT_PROJECT_DIR,
        "--profiles-dir", DBT_PROJECT_DIR,
        "--target", target,
    ]
    if select:
        dbt_cmd += ["--select", select]
    if exclude:
        dbt_cmd += ["--exclude", exclude]

    event_source = f"dbt.{select or command}"
    emit_event(EventPayload(
        event=PipelineEvent.DBT_RUN_STARTED,
        source="dbt",
        entity=select,
        metadata={"command": command, "select": select, "target": target},
    ))

    logger.info("Running dbt", extra={"command": " ".join(dbt_cmd)})
    try:
        result = subprocess.run(dbt_cmd, check=True, capture_output=True, text=True)
        logger.info("dbt output", extra={"stdout": result.stdout[-2000:]})
        emit_event(EventPayload(
            event=PipelineEvent.DBT_RUN_COMPLETED,
            source="dbt",
            entity=select,
            metadata={"command": command, "select": select},
        ))
    except subprocess.CalledProcessError as exc:
        logger.error("dbt command failed", extra={"stderr": exc.stderr[-2000:]})
        emit_event(EventPayload(
            event=PipelineEvent.DBT_RUN_FAILED,
            source="dbt",
            entity=select,
            error_message=exc.stderr[-500:],
            error_type="DbtRunError",
        ))
        raise
