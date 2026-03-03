from datetime import date, datetime
from typing import Optional

from ingestion.common.s3_writer import write_records
from ingestion.common.state_manager import write_last_extracted_at
from ingestion.sources.ecom_express.client import EcomExpressClient
from observability.event_emitter import emit_event
from observability.events import EventPayload, PipelineEvent

SOURCE = "ecom_express"
ENTITY = "manifests"


def run(partition_date: date, run_id: Optional[str] = None) -> int:
    emit_event(EventPayload(
        event=PipelineEvent.INGESTION_STARTED, source=SOURCE, entity=ENTITY, run_id=run_id,
    ))
    client = EcomExpressClient()
    response = client.get_manifests(params={"date": partition_date.isoformat()})
    records = response.get("manifests", [])
    if records:
        write_records(records, SOURCE, ENTITY, partition_date, chunk_index=0)
    write_last_extracted_at(SOURCE, ENTITY, datetime.utcnow())
    emit_event(EventPayload(
        event=PipelineEvent.INGESTION_COMPLETED, source=SOURCE, entity=ENTITY,
        run_id=run_id, records_count=len(records),
    ))
    return len(records)
