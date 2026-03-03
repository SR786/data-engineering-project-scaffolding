"""
Callable used by PythonOperator tasks for all ingestion DAGs.
Resolves the partition date from Airflow context and calls the appropriate extractor.
"""
import importlib
from datetime import date, timedelta

from observability.event_emitter import emit_event
from observability.events import EventPayload, PipelineEvent
from observability.logger import get_logger
from observability.middleware.airflow_logging import attach_airflow_context

logger = get_logger("stellarmind.orchestration.ingestion_operator")


def run_ingestion_task(source: str, entity: str, **context) -> int:
    """
    Resolves the execution date from Airflow context, imports the appropriate
    extractor module, runs it, and emits pipeline events.
    """
    attach_airflow_context(logger, context)

    execution_date = context.get("ds")
    partition_date = (
        date.fromisoformat(execution_date) - timedelta(days=1)
        if execution_date
        else date.today() - timedelta(days=1)
    )

    run_id = context.get("run_id", f"manual_{partition_date}")
    module_path = f"ingestion.sources.{source}.extractors.{entity}"

    logger.info(
        "Starting ingestion task",
        extra={"source": source, "entity": entity, "partition_date": str(partition_date)},
    )

    try:
        extractor = importlib.import_module(module_path)
        records = extractor.run(partition_date=partition_date, run_id=run_id)
        logger.info(
            "Ingestion task complete",
            extra={"source": source, "entity": entity, "records": records},
        )
        return records

    except Exception as exc:
        emit_event(EventPayload(
            event=PipelineEvent.INGESTION_FAILED,
            source=source, entity=entity, run_id=run_id,
            error_message=str(exc),
            error_type=type(exc).__name__,
        ))
        raise
