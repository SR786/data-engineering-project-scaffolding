from datetime import date, datetime
from typing import Optional

from ingestion.common.pagination import paginate_offset
from ingestion.common.s3_writer import write_records
from ingestion.common.state_manager import write_last_extracted_at
from ingestion.sources.shopify.client import ShopifyClient
from observability.event_emitter import emit_event
from observability.events import EventPayload, PipelineEvent
from observability.logger import get_logger

SOURCE = "shopify"
ENTITY = "products"
PAGE_SIZE = 250

logger = get_logger(f"stellarmind.ingestion.{SOURCE}.{ENTITY}")


def run(partition_date: date, run_id: Optional[str] = None) -> int:
    emit_event(EventPayload(
        event=PipelineEvent.INGESTION_STARTED, source=SOURCE, entity=ENTITY, run_id=run_id,
    ))
    client = ShopifyClient()
    total_records = 0

    def fetch_page(offset: int, limit: int) -> list[dict]:
        response = client.get_products(params={"limit": limit, "offset": offset})
        return response.get("products", [])

    for chunk_index, batch in enumerate(paginate_offset(fetch_page, page_size=PAGE_SIZE)):
        s3_path = write_records(batch, SOURCE, ENTITY, partition_date, chunk_index)
        total_records += len(batch)

    write_last_extracted_at(SOURCE, ENTITY, datetime.utcnow())
    emit_event(EventPayload(
        event=PipelineEvent.INGESTION_COMPLETED, source=SOURCE, entity=ENTITY,
        run_id=run_id, records_count=total_records,
    ))
    return total_records
