"""Canonical serialization and lineage hashing."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, is_dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Any


def canonical_value(value: Any) -> Any:
    """Convert public models to deterministic JSON-compatible values."""
    if is_dataclass(value) and not isinstance(value, type):
        return canonical_value(asdict(value))
    if isinstance(value, dict):
        return {str(key): canonical_value(item) for key, item in sorted(value.items())}
    if isinstance(value, list | tuple):
        return [canonical_value(item) for item in value]
    if isinstance(value, datetime):
        return value.isoformat().replace("+00:00", "Z")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return format(value, "f")
    return value


def canonical_bytes(value: Any) -> bytes:
    """Serialize with fixed ordering and no insignificant whitespace."""
    return (
        json.dumps(canonical_value(value), sort_keys=True, separators=(",", ":")) + "\n"
    ).encode()


def sha256(value: Any) -> str:
    """Hash canonical bytes."""
    return hashlib.sha256(canonical_bytes(value)).hexdigest()
