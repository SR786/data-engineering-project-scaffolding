import logging
import os
import time
from typing import Optional

import boto3
from botocore.exceptions import ClientError

from observability.logger import JsonFormatter


class CloudWatchHandler(logging.Handler):
    """
    Batching CloudWatch Logs handler.
    Sends log records to the configured log group / stream.
    """

    def __init__(
        self,
        log_group: str,
        log_stream: str,
        region: str,
        batch_size: int = 10,
    ) -> None:
        super().__init__()
        self.log_group = log_group
        self.log_stream = log_stream
        self.batch_size = batch_size
        self._buffer: list[dict] = []
        self._sequence_token: Optional[str] = None
        self._client = boto3.client("logs", region_name=region)
        self._ensure_log_stream()

    def _ensure_log_stream(self) -> None:
        try:
            self._client.create_log_stream(
                logGroupName=self.log_group,
                logStreamName=self.log_stream,
            )
        except ClientError as e:
            if e.response["Error"]["Code"] != "ResourceAlreadyExistsException":
                raise

    def emit(self, record: logging.LogRecord) -> None:
        self._buffer.append(
            {
                "timestamp": int(time.time() * 1000),
                "message": self.format(record),
            }
        )
        if len(self._buffer) >= self.batch_size:
            self.flush()

    def flush(self) -> None:
        if not self._buffer:
            return
        kwargs: dict = {
            "logGroupName": self.log_group,
            "logStreamName": self.log_stream,
            "logEvents": self._buffer,
        }
        if self._sequence_token:
            kwargs["sequenceToken"] = self._sequence_token
        try:
            response = self._client.put_log_events(**kwargs)
            self._sequence_token = response.get("nextSequenceToken")
        except ClientError:
            pass  # Do not crash the pipeline due to logging failures
        finally:
            self._buffer = []


def build_cloudwatch_handler() -> CloudWatchHandler:
    log_group = os.environ["CLOUDWATCH_LOG_GROUP"]
    stream_prefix = os.getenv("CLOUDWATCH_LOG_STREAM_PREFIX", "run")
    region = os.getenv("AWS_REGION", "ap-south-1")

    import socket
    log_stream = f"{stream_prefix}/{socket.gethostname()}"

    handler = CloudWatchHandler(
        log_group=log_group,
        log_stream=log_stream,
        region=region,
    )
    handler.setFormatter(JsonFormatter())
    return handler
