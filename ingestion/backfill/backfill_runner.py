"""
CLI entrypoint for triggering historical backfill runs.

Usage:
    python -m ingestion.backfill.backfill_runner \
        --source shopify --entity orders \
        --start-date 2025-09-01 --end-date 2026-03-01
"""
import argparse
import importlib
import sys
from datetime import date

from ingestion.backfill.date_chunker import chunk_count, daily_chunks
from observability.logger import get_logger

logger = get_logger("stellarmind.ingestion.backfill")

SUPPORTED_SOURCES: dict[str, list[str]] = {
    "shopify": ["orders", "products", "customers", "inventory"],
    "vinculum": ["orders", "returns", "inventory"],
    "ecom_express": ["shipments", "manifests", "ndr"],
}


def run_backfill(
    source: str,
    entity: str,
    start_date: date,
    end_date: date,
    dry_run: bool = False,
) -> None:
    if source not in SUPPORTED_SOURCES:
        raise ValueError(f"Unknown source '{source}'. Supported: {list(SUPPORTED_SOURCES)}")
    if entity not in SUPPORTED_SOURCES[source]:
        raise ValueError(f"Unknown entity '{entity}' for source '{source}'.")

    module_path = f"ingestion.sources.{source}.extractors.{entity}"
    extractor = importlib.import_module(module_path)

    total_days = chunk_count(start_date, end_date)
    logger.info(
        "Starting backfill",
        extra={"source": source, "entity": entity, "start_date": str(start_date),
               "end_date": str(end_date), "total_days": total_days, "dry_run": dry_run},
    )

    total_records = 0
    for day_num, partition_date in enumerate(daily_chunks(start_date, end_date), start=1):
        logger.info(
            f"Processing day {day_num}/{total_days}",
            extra={"source": source, "entity": entity, "date": str(partition_date)},
        )
        if not dry_run:
            records = extractor.run(partition_date=partition_date, run_id=f"backfill_{partition_date}")
            total_records += records

    logger.info(
        "Backfill complete",
        extra={"source": source, "entity": entity, "total_records": total_records, "dry_run": dry_run},
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Stellarmind historical backfill runner")
    parser.add_argument("--source", required=True, choices=list(SUPPORTED_SOURCES))
    parser.add_argument("--entity", required=True)
    parser.add_argument("--start-date", required=True, help="YYYY-MM-DD")
    parser.add_argument("--end-date", required=True, help="YYYY-MM-DD")
    parser.add_argument("--dry-run", action="store_true", help="Log without writing to S3")
    args = parser.parse_args()

    run_backfill(
        source=args.source,
        entity=args.entity,
        start_date=date.fromisoformat(args.start_date),
        end_date=date.fromisoformat(args.end_date),
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    main()
