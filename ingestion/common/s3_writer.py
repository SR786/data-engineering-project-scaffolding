"""
Writes extracted records to S3 in partitioned JSONL format.
Path convention: s3://{bucket}/{source}/{entity}/date={YYYY-MM-DD}/{filename}.jsonl.gz
Writes a _manifest.json alongside each partition for auditability.
"""
import gzip
import hashlib
import json
import os
from datetime import date
from typing import Any

import boto3
from botocore.exceptions import ClientError

from observability.logger import get_logger

logger = get_logger("stellarmind.ingestion.s3_writer")


def build_s3_path(source: str, entity: str, partition_date: date, chunk_index: int = 0) -> str:
    """Returns the S3 key for a given source/entity/date/chunk."""
    filename = f"{entity}_{partition_date.strftime('%Y%m%d')}_{chunk_index:04d}.jsonl.gz"
    return f"{source}/{entity}/date={partition_date.isoformat()}/{filename}"


def write_records(
    records: list[dict[str, Any]],
    source: str,
    entity: str,
    partition_date: date,
    chunk_index: int = 0,
    bucket: str | None = None,
) -> str:
    """
    Serialise records to gzipped JSONL and upload to S3.
    Returns the full S3 URI of the written object.
    """
    bucket = bucket or os.environ["S3_RAW_BUCKET"]
    s3_key = build_s3_path(source, entity, partition_date, chunk_index)

    body = _serialize_records(records)
    checksum = hashlib.md5(body).hexdigest()

    s3 = boto3.client("s3", region_name=os.getenv("AWS_REGION", "ap-south-1"))
    s3.put_object(
        Bucket=bucket,
        Key=s3_key,
        Body=body,
        ContentType="application/gzip",
        Metadata={"source": source, "entity": entity, "records": str(len(records))},
    )

    s3_uri = f"s3://{bucket}/{s3_key}"
    logger.info(
        "Records written to S3",
        extra={
            "source": source,
            "entity": entity,
            "s3_path": s3_uri,
            "records_count": len(records),
            "chunk_index": chunk_index,
        },
    )

    _write_manifest(s3, bucket, source, entity, partition_date, s3_key, len(records), checksum)
    return s3_uri


def _serialize_records(records: list[dict[str, Any]]) -> bytes:
    lines = "\n".join(json.dumps(r, default=str) for r in records)
    return gzip.compress(lines.encode("utf-8"))


def _write_manifest(
    s3,
    bucket: str,
    source: str,
    entity: str,
    partition_date: date,
    data_key: str,
    record_count: int,
    checksum: str,
) -> None:
    manifest = {
        "source": source,
        "entity": entity,
        "partition_date": partition_date.isoformat(),
        "data_key": data_key,
        "record_count": record_count,
        "md5_checksum": checksum,
    }
    manifest_key = f"{source}/{entity}/date={partition_date.isoformat()}/_manifest.json"
    s3.put_object(
        Bucket=bucket,
        Key=manifest_key,
        Body=json.dumps(manifest, indent=2).encode("utf-8"),
        ContentType="application/json",
    )
