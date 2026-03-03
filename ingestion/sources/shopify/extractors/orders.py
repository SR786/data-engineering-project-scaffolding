"""
Shopify Orders extractor.
Supports both incremental (updated_at_min) and historical (date range) modes.
"""
from datetime import date, datetime
from typing import Optional

from ingestion.common.pagination import paginate_cursor
from ingestion.common.s3_writer import write_records
from ingestion.common.schema_validator import validate_records
from ingestion.common.state_manager import read_last_extracted_at, write_last_extracted_at
from ingestion.sources.shopify.client import ShopifyClient
from observability.event_emitter import emit_event
from observability.events import EventPayload, PipelineEvent
from observability.logger import get_logger

SOURCE = "shopify"
ENTITY = "orders"
PAGE_SIZE = 250

logger = get_logger(f"stellarmind.ingestion.{SOURCE}.{ENTITY}")


def run(
    partition_date: date,
    run_id: Optional[str] = None,
    force_full: bool = False,
) -> int:
    """
    Extract Shopify orders for a given date partition.
    Returns the total number of records written to S3.
    """
    emit_event(EventPayload(
        event=PipelineEvent.INGESTION_STARTED,
        source=SOURCE, entity=ENTITY, run_id=run_id,
        metadata={"partition_date": partition_date.isoformat()},
    ))

    client = ShopifyClient()
    last_extracted = None if force_full else read_last_extracted_at(SOURCE, ENTITY)

    params = {
        "limit": PAGE_SIZE,
        "status": "any",
        "created_at_min": f"{partition_date}T00:00:00Z",
        "created_at_max": f"{partition_date}T23:59:59Z",
    }
    if last_extracted:
        params["updated_at_min"] = last_extracted.isoformat()

    total_records = 0
    chunk_index = 0

    def fetch_page(cursor: Optional[str]) -> tuple[list[dict], Optional[str]]:
        page_params = {**params}
        if cursor:
            page_params["page_info"] = cursor
            page_params.pop("created_at_min", None)
            page_params.pop("created_at_max", None)
            page_params.pop("updated_at_min", None)
        response = client.get_orders(params=page_params)
        records = response.get("orders", [])
        next_cursor = response.get("next_page_info")
        return records, next_cursor

    for batch in paginate_cursor(fetch_page):
        valid_records = validate_records(batch, SOURCE, ENTITY, raise_on_first_error=False)
        if valid_records:
            emit_event(EventPayload(
                event=PipelineEvent.INGESTION_CHUNK_STARTED,
                source=SOURCE, entity=ENTITY, run_id=run_id,
                records_count=len(valid_records), metadata={"chunk_index": chunk_index},
            ))
            s3_path = write_records(valid_records, SOURCE, ENTITY, partition_date, chunk_index)
            emit_event(EventPayload(
                event=PipelineEvent.INGESTION_CHUNK_SAVED,
                source=SOURCE, entity=ENTITY, run_id=run_id,
                records_count=len(valid_records), s3_path=s3_path,
                metadata={"chunk_index": chunk_index},
            ))
            total_records += len(valid_records)
            chunk_index += 1

    write_last_extracted_at(SOURCE, ENTITY, datetime.utcnow())
    emit_event(EventPayload(
        event=PipelineEvent.INGESTION_COMPLETED,
        source=SOURCE, entity=ENTITY, run_id=run_id,
        records_count=total_records,
        metadata={"partition_date": partition_date.isoformat()},
    ))
    return total_records
