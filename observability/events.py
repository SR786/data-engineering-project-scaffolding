from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional


class PipelineEvent(str, Enum):
    # ── Ingestion lifecycle ───────────────────────────────────────────────────
    INGESTION_STARTED = "INGESTION_STARTED"
    INGESTION_COMPLETED = "INGESTION_COMPLETED"
    INGESTION_FAILED = "INGESTION_FAILED"
    INGESTION_SKIPPED = "INGESTION_SKIPPED"
    INGESTION_CHUNK_STARTED = "INGESTION_CHUNK_STARTED"
    INGESTION_CHUNK_SAVED = "INGESTION_CHUNK_SAVED"

    # ── dbt lifecycle ─────────────────────────────────────────────────────────
    DBT_RUN_STARTED = "DBT_RUN_STARTED"
    DBT_RUN_COMPLETED = "DBT_RUN_COMPLETED"
    DBT_RUN_FAILED = "DBT_RUN_FAILED"
    DBT_TEST_STARTED = "DBT_TEST_STARTED"
    DBT_TEST_COMPLETED = "DBT_TEST_COMPLETED"
    DBT_TEST_FAILED = "DBT_TEST_FAILED"

    # ── Pipeline-level ────────────────────────────────────────────────────────
    PIPELINE_STARTED = "PIPELINE_STARTED"
    PIPELINE_COMPLETED = "PIPELINE_COMPLETED"
    PIPELINE_FAILED = "PIPELINE_FAILED"

    # ── State management ──────────────────────────────────────────────────────
    STATE_READ = "STATE_READ"
    STATE_WRITTEN = "STATE_WRITTEN"
    STATE_RESET = "STATE_RESET"


@dataclass
class EventPayload:
    event: PipelineEvent
    source: str                           # shopify | vinculum | ecom_express | dbt
    entity: Optional[str] = None          # orders | shipments | fct_sales__orders
    run_id: Optional[str] = None          # Airflow run_id or a generated UUID
    dag_id: Optional[str] = None
    task_id: Optional[str] = None
    environment: str = "dev"
    records_count: Optional[int] = None
    s3_path: Optional[str] = None
    dbt_model: Optional[str] = None
    duration_ms: Optional[int] = None
    error_message: Optional[str] = None
    error_type: Optional[str] = None      # APIError | S3WriteError | ValidationError
    metadata: dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    )

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}
