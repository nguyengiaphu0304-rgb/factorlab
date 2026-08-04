"""Bounded immutable public models."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Final
from unicodedata import normalize

SCHEMA_VERSION: Final = "factorlab.observations.v1"
MAX_ID_LENGTH: Final = 64
MAX_SOURCE_LENGTH: Final = 256
MAX_OBSERVATIONS: Final = 100_000
MAX_DECIMAL_PLACES: Final = 8


class ValidationError(ValueError):
    """Raised when untrusted research input violates the public contract."""


def normalized_id(value: str, *, field: str) -> str:
    """Return a canonical identifier or fail closed."""
    raw = value.strip()
    candidate = normalize("NFC", raw)
    if not candidate or len(candidate) > MAX_ID_LENGTH:
        raise ValidationError(f"{field} must contain 1..{MAX_ID_LENGTH} characters")
    if any(ord(character) < 32 for character in candidate):
        raise ValidationError(f"{field} contains a control character")
    if raw != candidate:
        raise ValidationError(f"{field} must use NFC normalization")
    return candidate


def utc(value: datetime, *, field: str) -> datetime:
    """Require an aware UTC instant."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValidationError(f"{field} must be timezone-aware")
    return value.astimezone(UTC)


def positive_decimal(value: Decimal | None, *, field: str) -> Decimal | None:
    """Validate a bounded positive finite decimal while preserving missingness."""
    if value is None:
        return None
    if not value.is_finite() or value <= 0:
        raise ValidationError(f"{field} must be finite and positive")
    exponent = value.as_tuple().exponent
    if not isinstance(exponent, int):
        raise ValidationError(f"{field} must be finite")
    if max(0, -exponent) > MAX_DECIMAL_PLACES:
        raise ValidationError(f"{field} exceeds {MAX_DECIMAL_PLACES} decimal places")
    return value


@dataclass(frozen=True, slots=True)
class Provenance:
    """Dataset-level lineage required for every report."""

    dataset_id: str
    source: str
    license: str
    retrieved_at: datetime
    schema_version: str = SCHEMA_VERSION

    def __post_init__(self) -> None:
        object.__setattr__(self, "dataset_id", normalized_id(self.dataset_id, field="dataset_id"))
        source = self.source.strip()
        license_name = self.license.strip()
        if not source or len(source) > MAX_SOURCE_LENGTH:
            raise ValidationError("source is required and bounded")
        if not license_name or len(license_name) > MAX_ID_LENGTH:
            raise ValidationError("license is required and bounded")
        if self.schema_version != SCHEMA_VERSION:
            raise ValidationError("unsupported schema_version")
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "license", license_name)
        object.__setattr__(self, "retrieved_at", utc(self.retrieved_at, field="retrieved_at"))


@dataclass(frozen=True, slots=True)
class Observation:
    """A versioned security record with separate event and availability time."""

    security_id: str
    event_at: datetime
    available_at: datetime
    revision: int
    close: Decimal | None
    shares_outstanding: Decimal | None
    book_equity: Decimal | None

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "security_id", normalized_id(self.security_id, field="security_id")
        )
        event_at = utc(self.event_at, field="event_at")
        available_at = utc(self.available_at, field="available_at")
        if available_at < event_at:
            raise ValidationError("available_at cannot precede event_at")
        if self.revision < 0 or self.revision > 1_000_000:
            raise ValidationError("revision is outside the supported range")
        object.__setattr__(self, "event_at", event_at)
        object.__setattr__(self, "available_at", available_at)
        object.__setattr__(self, "close", positive_decimal(self.close, field="close"))
        object.__setattr__(
            self,
            "shares_outstanding",
            positive_decimal(self.shares_outstanding, field="shares_outstanding"),
        )
        object.__setattr__(
            self, "book_equity", positive_decimal(self.book_equity, field="book_equity")
        )


@dataclass(frozen=True, slots=True)
class FactorScore:
    """Deterministic book-to-market score for one security."""

    security_id: str
    event_at: str
    available_at: str
    revision: int
    book_to_market: str
    rank: int


@dataclass(frozen=True, slots=True)
class Exclusion:
    """An observation deliberately retained outside the scored universe."""

    security_id: str
    reason: str


@dataclass(frozen=True, slots=True)
class ResearchReport:
    """Canonical point-in-time report with lineage and explicit exclusions."""

    schema_version: str
    as_of: str
    provenance_sha256: str
    observations_sha256: str
    eligible_count: int
    exclusion_count: int
    evidence_status: str
    scores: tuple[FactorScore, ...]
    exclusions: tuple[Exclusion, ...]
    report_sha256: str
