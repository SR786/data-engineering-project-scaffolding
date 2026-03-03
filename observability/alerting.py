import json
import os
from typing import Optional

import requests

from observability.events import EventPayload
from observability.logger import get_logger

logger = get_logger("stellarmind.observability.alerting")


def send_slack_alert(payload: EventPayload) -> None:
    webhook_url = os.getenv("SLACK_ALERT_WEBHOOK_URL", "")
    if not webhook_url:
        logger.warning("SLACK_ALERT_WEBHOOK_URL not set — skipping alert")
        return

    message = _build_slack_message(payload)
    response = requests.post(webhook_url, json=message, timeout=10)
    response.raise_for_status()
    logger.info("Slack alert sent", extra={"event": payload.event, "source": payload.source})


def _build_slack_message(payload: EventPayload) -> dict:
    env = os.getenv("ENV", "dev").upper()
    error_text = f"\n*Error:* `{payload.error_message}`" if payload.error_message else ""

    return {
        "text": f":red_circle: *[{env}] Pipeline Failure — {payload.event}*",
        "blocks": [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": (
                        f":red_circle: *[{env}] {payload.event}*\n"
                        f"*Source:* `{payload.source}`"
                        + (f"  *Entity:* `{payload.entity}`" if payload.entity else "")
                        + (f"\n*DAG:* `{payload.dag_id}`  *Task:* `{payload.task_id}`" if payload.dag_id else "")
                        + error_text
                        + f"\n*Time:* {payload.timestamp}"
                    ),
                },
            }
        ],
    }
