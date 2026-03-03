"""
Verifies that all expected S3 partitions have landed before dbt models run.
Used as a gate between the ingestion TaskGroup and the dbt TaskGroup.
"""
import os
from datetime import date, timedelta
from typing import Optional

import boto3
from botocore.exceptions import ClientError

from observability.logger import get_logger

logger = get_logger("stellarmind.orchestration.s3_partition_sensor")


def wait_for_s3_partition(sources: list[str], **context) -> None:
    """
    Checks that at least one data file exists in S3 for each source for yesterday's date.
    Raises if any partition is missing.
    """
    execution_date = context.get("ds")
    partition_date = (
        date.fromisoformat(execution_date) - timedelta(days=1)
        if execution_date
        else date.today() - timedelta(days=1)
    )

    bucket = os.environ["S3_RAW_BUCKET"]
    s3 = boto3.client("s3", region_name=os.getenv("AWS_REGION", "ap-south-1"))
    missing = []

    for source in sources:
        prefix = f"{source}/"
        partition_prefix = f"date={partition_date.isoformat()}/"

        paginator = s3.get_paginator("list_objects_v2")
        found = False
        for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
            for obj in page.get("Contents", []):
                if partition_prefix in obj["Key"] and obj["Key"].endswith(".jsonl.gz"):
                    found = True
                    break
            if found:
                break

        if found:
            logger.info("S3 partition found", extra={"source": source, "date": str(partition_date)})
        else:
            logger.warning("S3 partition missing", extra={"source": source, "date": str(partition_date)})
            missing.append(source)

    if missing:
        raise RuntimeError(
            f"S3 partitions missing for date={partition_date} — sources: {missing}. "
            "Ingestion may have failed or is still running."
        )
