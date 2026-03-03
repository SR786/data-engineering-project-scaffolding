from datetime import date, datetime
from typing import Optional

from ingestion.common.pagination import paginate_offset
from ingestion.common.s3_writer import write_records
from ingestion.common.state_manager import write_last_extracted_at
from ingestion.sources.ecom_express.client import EcomExpressClient
from observability.event_emitter import emit_event
from observability.events import EventPayload, PipelineEvent

SOURCE = "ecom_express"
ENTITY = "shipments"


def run(partition_date: date, run_id: Optional[str] = None) -> int:
    emit_event(EventPayload(
        event=PipelineEvent.INGESTION_STARTED, source=SOURCE, entity=ENTITY, run_id=run_id,
    ))
    client = EcomExpressClient()
    total_records = 0

    def fetch_page(offset: int, limit: int) -> list[dict]:
        response = client.get_shipments(params={
            "limit": limit, "offset": offset,
            "date": partition_date.isoformat(),
        })
        return response.get("objects", [])

    for chunk_index, batch in enumerate(paginate_offset(fetch_page)):
        write_records(batch, SOURCE, ENTITY, partition_date, chunk_index)
        total_records += len(batch)

    write_last_extracted_at(SOURCE, ENTITY, datetime.utcnow())
    emit_event(EventPayload(
        event=PipelineEvent.INGESTION_COMPLETED, source=SOURCE, entity=ENTITY,
        run_id=run_id, records_count=total_records,
    ))
    return total_records
