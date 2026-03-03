"""
Validates extracted records against JSON Schema definitions.
Fails fast if upstream API responses change shape unexpectedly.
"""
import json
from pathlib import Path
from typing import Any

import jsonschema
from jsonschema import ValidationError

from observability.logger import get_logger

logger = get_logger("stellarmind.ingestion.schema_validator")


class SchemaValidationError(Exception):
    pass


def load_schema(source: str, entity: str) -> dict:
    schema_path = Path(__file__).parent.parent / "sources" / source / "schemas" / f"{entity}.json"
    if not schema_path.exists():
        raise FileNotFoundError(f"Schema not found: {schema_path}")
    return json.loads(schema_path.read_text())


def validate_record(record: dict[str, Any], source: str, entity: str, schema: dict | None = None) -> None:
    """Raises SchemaValidationError if record does not match the schema."""
    if schema is None:
        schema = load_schema(source, entity)
    try:
        jsonschema.validate(instance=record, schema=schema)
    except ValidationError as exc:
        raise SchemaValidationError(
            f"Schema validation failed for {source}/{entity}: {exc.message}"
        ) from exc


def validate_records(
    records: list[dict[str, Any]],
    source: str,
    entity: str,
    raise_on_first_error: bool = True,
) -> list[dict[str, Any]]:
    """
    Validates a list of records. Returns only valid records.
    If raise_on_first_error=True, raises on the first invalid record.
    """
    schema = load_schema(source, entity)
    valid, invalid = [], []

    for record in records:
        try:
            validate_record(record, source, entity, schema=schema)
            valid.append(record)
        except SchemaValidationError as exc:
            if raise_on_first_error:
                raise
            logger.warning("Invalid record skipped", extra={"source": source, "entity": entity, "error": str(exc)})
            invalid.append(record)

    if invalid:
        logger.warning(
            f"Schema validation: {len(invalid)} invalid records dropped out of {len(records)}",
            extra={"source": source, "entity": entity},
        )
    return valid
