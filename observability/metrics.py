import os
from typing import Optional

import boto3

from observability.logger import get_logger

logger = get_logger("stellarmind.observability.metrics")

_cw_client = None


def _get_client():
    global _cw_client
    if _cw_client is None:
        _cw_client = boto3.client("cloudwatch", region_name=os.getenv("AWS_REGION", "ap-south-1"))
    return _cw_client


def record_records_ingested(source: str, entity: str, count: int) -> None:
    _put_metric("RecordsIngested", count, {"Source": source, "Entity": entity})


def record_api_latency(source: str, duration_ms: int) -> None:
    _put_metric("APILatencyMs", duration_ms, {"Source": source}, unit="Milliseconds")


def record_dbt_model_duration(model: str, duration_s: float) -> None:
    _put_metric("DbtModelDurationSeconds", duration_s, {"Model": model}, unit="Seconds")


def record_ingestion_failure(source: str, entity: str) -> None:
    _put_metric("IngestionFailures", 1, {"Source": source, "Entity": entity})


def _put_metric(
    name: str,
    value: float,
    dimensions: dict[str, str],
    unit: str = "Count",
) -> None:
    if os.getenv("ENABLE_CLOUDWATCH_LOGGING", "false").lower() != "true":
        logger.debug(f"[metrics dry-run] {name}={value} {dimensions}")
        return
    try:
        _get_client().put_metric_data(
            Namespace="Stellarmind/Pipeline",
            MetricData=[
                {
                    "MetricName": name,
                    "Dimensions": [{"Name": k, "Value": v} for k, v in dimensions.items()],
                    "Value": value,
                    "Unit": unit,
                }
            ],
        )
    except Exception as exc:
        logger.warning("Failed to publish metric", extra={"metric": name, "error": str(exc)})
