import json
import os
from typing import Optional

from observability.events import EventPayload, PipelineEvent
from observability.logger import get_logger

logger = get_logger("stellarmind.observability.event_emitter")

_FAILURE_EVENTS = {
    PipelineEvent.INGESTION_FAILED,
    PipelineEvent.DBT_RUN_FAILED,
    PipelineEvent.DBT_TEST_FAILED,
    PipelineEvent.PIPELINE_FAILED,
}


def emit_event(payload: EventPayload) -> None:
    """
    Emit a pipeline event to all configured sinks:
      - stdout (always, via structured logger)
      - CloudWatch (when ENABLE_CLOUDWATCH_LOGGING=true)
      - Slack/SNS alert (when ENABLE_SLACK_ALERTS=true and event is a failure)
    """
    payload_dict = payload.to_dict()

    log_level = "error" if payload.event in _FAILURE_EVENTS else "info"
    getattr(logger, log_level)(
        f"Pipeline event: {payload.event}",
        extra=payload_dict,
    )

    if _should_alert(payload):
        _send_alert(payload)


def _should_alert(payload: EventPayload) -> bool:
    return (
        os.getenv("ENABLE_SLACK_ALERTS", "false").lower() == "true"
        and payload.event in _FAILURE_EVENTS
    )


def _send_alert(payload: EventPayload) -> None:
    try:
        from observability.alerting import send_slack_alert
        send_slack_alert(payload)
    except Exception as exc:
        logger.warning("Failed to send alert", extra={"error": str(exc)})
