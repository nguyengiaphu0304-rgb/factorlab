"""Strict JSON input/output boundary."""

from __future__ import annotations

import json
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from factorlab.canonical import canonical_bytes
from factorlab.models import Observation, Provenance, ResearchReport, ValidationError

MAX_INPUT_BYTES = 8_000_000


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValidationError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def read_dataset(path: Path) -> tuple[Provenance, tuple[Observation, ...]]:
    """Read a bounded strict JSON dataset."""
    raw = path.read_bytes()
    if len(raw) > MAX_INPUT_BYTES:
        raise ValidationError("input byte budget exceeded")
    try:
        payload = json.loads(raw, object_pairs_hook=_strict_object)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValidationError("invalid UTF-8 JSON") from error
    if not isinstance(payload, dict) or set(payload) != {"provenance", "observations"}:
        raise ValidationError("dataset fields do not match the schema")
    provenance_data = payload["provenance"]
    rows = payload["observations"]
    if not isinstance(provenance_data, dict) or not isinstance(rows, list):
        raise ValidationError("invalid dataset structure")
    try:
        provenance = Provenance(
            dataset_id=str(provenance_data["dataset_id"]),
            source=str(provenance_data["source"]),
            license=str(provenance_data["license"]),
            retrieved_at=datetime.fromisoformat(
                str(provenance_data["retrieved_at"]).replace("Z", "+00:00")
            ),
            schema_version=str(provenance_data["schema_version"]),
        )
        observations = tuple(
            Observation(
                security_id=str(row["security_id"]),
                event_at=datetime.fromisoformat(str(row["event_at"]).replace("Z", "+00:00")),
                available_at=datetime.fromisoformat(
                    str(row["available_at"]).replace("Z", "+00:00")
                ),
                revision=int(row["revision"]),
                close=None if row.get("close") is None else Decimal(str(row["close"])),
                shares_outstanding=None
                if row.get("shares_outstanding") is None
                else Decimal(str(row["shares_outstanding"])),
                book_equity=None
                if row.get("book_equity") is None
                else Decimal(str(row["book_equity"])),
            )
            for row in rows
            if isinstance(row, dict)
        )
    except (KeyError, TypeError, ValueError, InvalidOperation) as error:
        raise ValidationError("dataset value does not match the schema") from error
    if len(observations) != len(rows):
        raise ValidationError("every observation must be an object")
    return provenance, observations


def write_report(path: Path, report: ResearchReport) -> None:
    """Atomically write canonical report bytes."""
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_bytes(canonical_bytes(report))
    temporary.replace(path)
