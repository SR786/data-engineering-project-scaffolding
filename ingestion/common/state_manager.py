"""
Reads and writes incremental extraction state to S3.
State file path: s3://{artifacts_bucket}/state/{source}/{entity}/state.json
"""
import json
import os
from datetime import datetime, timezone
from typing import Optional

import boto3
from botocore.exceptions import ClientError

from observability.events import EventPayload, PipelineEvent
from observability.event_emitter import emit_event
from observability.logger import get_logger

logger = get_logger("stellarmind.ingestion.state_manager")


def _state_key(source: str, entity: str) -> str:
    return f"state/{source}/{entity}/state.json"


def read_last_extracted_at(source: str, entity: str) -> Optional[datetime]:
    """
    Returns the last successfully extracted timestamp for a source/entity,
    or None if no state exists (triggers a full historical load).
    """
    bucket = os.environ["S3_ARTIFACTS_BUCKET"]
    key = _state_key(source, entity)
    s3 = boto3.client("s3", region_name=os.getenv("AWS_REGION", "ap-south-1"))

    try:
        obj = s3.get_object(Bucket=bucket, Key=key)
        state = json.loads(obj["Body"].read())
        last_extracted_at = datetime.fromisoformat(state["last_extracted_at"])
        emit_event(EventPayload(event=PipelineEvent.STATE_READ, source=source, entity=entity,
                                metadata={"last_extracted_at": state["last_extracted_at"]}))
        return last_extracted_at
    except ClientError as e:
        if e.response["Error"]["Code"] in ("NoSuchKey", "404"):
            logger.info("No state found — will run full load", extra={"source": source, "entity": entity})
            return None
        raise


def write_last_extracted_at(source: str, entity: str, extracted_at: datetime) -> None:
    """Persists the extraction watermark after a successful run."""
    bucket = os.environ["S3_ARTIFACTS_BUCKET"]
    key = _state_key(source, entity)
    s3 = boto3.client("s3", region_name=os.getenv("AWS_REGION", "ap-south-1"))

    state = {
        "source": source,
        "entity": entity,
        "last_extracted_at": extracted_at.isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    s3.put_object(
        Bucket=bucket,
        Key=key,
        Body=json.dumps(state, indent=2).encode("utf-8"),
        ContentType="application/json",
    )
    emit_event(EventPayload(event=PipelineEvent.STATE_WRITTEN, source=source, entity=entity,
                            metadata={"last_extracted_at": extracted_at.isoformat()}))


def reset_state(source: str, entity: str) -> None:
    """Deletes state to force a full historical reload on next run."""
    bucket = os.environ["S3_ARTIFACTS_BUCKET"]
    key = _state_key(source, entity)
    s3 = boto3.client("s3", region_name=os.getenv("AWS_REGION", "ap-south-1"))
    s3.delete_object(Bucket=bucket, Key=key)
    emit_event(EventPayload(event=PipelineEvent.STATE_RESET, source=source, entity=entity))
    logger.info("State reset — next run will perform full load", extra={"source": source, "entity": entity})
