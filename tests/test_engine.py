from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from factorlab.engine import build_report, verify_report
from factorlab.models import Observation, Provenance, ValidationError


def instant(day: int) -> datetime:
    return datetime(2026, 1, day, tzinfo=UTC)


def observation(
    security: str,
    *,
    available: int,
    revision: int = 0,
    book: Decimal | None = Decimal(500),
    close: Decimal | None = Decimal(10),
    shares: Decimal | None = Decimal(100),
) -> Observation:
    return Observation(security, instant(1), instant(available), revision, close, shares, book)


def provenance(*, retrieved: int = 20) -> Provenance:
    return Provenance("synthetic", "project fixture", "CC0-1.0", instant(retrieved))


def test_late_restatement_does_not_change_earlier_snapshot() -> None:
    rows = (
        observation("A", available=5, book=Decimal(500)),
        observation("A", available=15, revision=1, book=Decimal(900)),
        observation("B", available=4, book=Decimal(400)),
        observation("C", available=6, book=Decimal(300)),
    )
    report = build_report(provenance(), rows, as_of=instant(10))
    score = next(item for item in report.scores if item.security_id == "A")
    assert score.revision == 0
    assert score.book_to_market == "0.50000000"
    assert report.evidence_status == "sufficient"


def test_available_exactly_at_as_of_is_allowed() -> None:
    report = build_report(
        provenance(),
        (observation("A", available=10),),
        as_of=instant(10),
    )
    assert report.eligible_count == 1


def test_missing_input_is_an_explicit_exclusion() -> None:
    report = build_report(
        provenance(),
        (observation("A", available=5, book=None),),
        as_of=instant(10),
    )
    assert report.eligible_count == 0
    assert report.exclusion_count == 1
    assert report.exclusions[0].reason == "missing:book_equity"


def test_order_does_not_change_report() -> None:
    rows = tuple(observation(name, available=5) for name in ("A", "B", "C"))
    assert build_report(provenance(), rows, as_of=instant(10)) == build_report(
        provenance(), tuple(reversed(rows)), as_of=instant(10)
    )


def test_duplicate_identity_fails() -> None:
    row = observation("A", available=5)
    with pytest.raises(ValidationError, match="duplicate"):
        build_report(provenance(), (row, row), as_of=instant(10))


def test_retrieval_before_availability_fails() -> None:
    with pytest.raises(ValidationError, match="retrieved_at"):
        build_report(provenance(retrieved=5), (observation("A", available=10),), as_of=instant(10))


def test_tampered_report_fails_replay() -> None:
    rows = (observation("A", available=5),)
    report = build_report(provenance(), rows, as_of=instant(10))
    assert verify_report(report, provenance(), rows)
    assert not verify_report(replace(report, eligible_count=99), provenance(), rows)


def test_rank_is_descending_with_security_tie_break() -> None:
    rows = (
        observation("B", available=5, book=Decimal(500)),
        observation("A", available=5, book=Decimal(500)),
        observation("C", available=5, book=Decimal(250)),
    )
    report = build_report(provenance(), rows, as_of=instant(10))
    assert [item.security_id for item in report.scores] == ["A", "B", "C"]
