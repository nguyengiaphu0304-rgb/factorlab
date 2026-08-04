from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from factorlab.models import ValidationError
from factorlab.returns import (
    PeriodReturn,
    UniverseMembership,
    build_return_report,
    verify_return_report,
)

FORMATION = date(2026, 1, 31)
END = date(2026, 2, 28)
AS_OF = datetime(2026, 3, 2, tzinfo=UTC)


def membership(
    security: str, *, start: date = date(2025, 1, 1), end: date | None = None, announced: int = 1
) -> UniverseMembership:
    return UniverseMembership(security, start, end, datetime(2025, 1, announced, tzinfo=UTC))


def period_return(
    security: str,
    *,
    start: str = "10",
    end: str | None = "11",
    dividend: str = "0",
    split: str = "1",
    delisting: str | None = None,
    available_day: int = 1,
) -> PeriodReturn:
    return PeriodReturn(
        security,
        FORMATION,
        END,
        datetime(2026, 3, available_day, tzinfo=UTC),
        Decimal(start),
        None if end is None else Decimal(end),
        Decimal(dividend),
        Decimal(split),
        None if delisting is None else Decimal(delisting),
    )


def test_complete_equal_weight_return_includes_split_dividend_and_delisting() -> None:
    memberships = tuple(membership(name) for name in ("A", "B", "C"))
    returns = (
        period_return("A", end="5", split="2"),
        period_return("B", end="10", dividend="1"),
        period_return("C", end=None, delisting="-1"),
    )
    report = build_return_report(
        memberships, returns, formation_date=FORMATION, period_end=END, evaluation_as_of=AS_OF
    )
    assert [item.return_value for item in report.security_returns] == [
        "0.00000000",
        "0.10000000",
        "-1.00000000",
    ]
    assert report.portfolio_return == "-0.30000000"
    assert report.evidence_status == "complete"
    assert report.security_returns[-1].terminal_state == "delisted"
    assert verify_return_report(report, memberships, returns)


def test_missing_return_blocks_portfolio_average() -> None:
    report = build_return_report(
        (membership("A"), membership("B")),
        (period_return("A"),),
        formation_date=FORMATION,
        period_end=END,
        evaluation_as_of=AS_OF,
    )
    assert report.portfolio_return is None
    assert report.missing_returns[0].security_id == "B"
    assert report.evidence_status == "insufficient_evidence"


def test_future_available_return_is_missing() -> None:
    report = build_return_report(
        (membership("A"),),
        (period_return("A", available_day=3),),
        formation_date=FORMATION,
        period_end=END,
        evaluation_as_of=AS_OF,
    )
    assert report.missing_returns[0].reason == "no_available_record"


def test_future_announced_membership_cannot_enter_formation_universe() -> None:
    future = UniverseMembership(
        "FUTURE",
        date(2025, 1, 1),
        None,
        datetime(2026, 3, 3, tzinfo=UTC),
    )
    report = build_return_report(
        (membership("A"), future),
        (period_return("A"), period_return("FUTURE")),
        formation_date=FORMATION,
        period_end=END,
        evaluation_as_of=AS_OF,
    )
    assert report.constituent_count == 1
    assert report.security_returns[0].security_id == "A"


def test_half_open_membership_excludes_end_date() -> None:
    report = build_return_report(
        (membership("A", end=FORMATION),),
        (period_return("A"),),
        formation_date=FORMATION,
        period_end=END,
        evaluation_as_of=AS_OF,
    )
    assert report.constituent_count == 0


def test_overlapping_memberships_fail_closed() -> None:
    with pytest.raises(ValidationError, match="overlapping"):
        build_return_report(
            (
                membership("A", end=date(2026, 2, 1)),
                membership("A", start=date(2026, 1, 1)),
            ),
            (),
            formation_date=FORMATION,
            period_end=END,
            evaluation_as_of=AS_OF,
        )


def test_terminal_states_are_mutually_exclusive() -> None:
    with pytest.raises(ValidationError, match="mutually exclusive"):
        period_return("A", end="1", delisting="-1")


def test_invalid_split_factor_fails() -> None:
    with pytest.raises(ValidationError, match="positive"):
        period_return("A", split="0")


def test_duplicate_return_identity_fails() -> None:
    item = period_return("A")
    with pytest.raises(ValidationError, match="duplicate return"):
        build_return_report(
            (membership("A"),),
            (item, item),
            formation_date=FORMATION,
            period_end=END,
            evaluation_as_of=AS_OF,
        )


def test_input_order_does_not_change_lineage() -> None:
    memberships = (membership("A"), membership("B"))
    returns = (period_return("A"), period_return("B"))
    left = build_return_report(
        memberships, returns, formation_date=FORMATION, period_end=END, evaluation_as_of=AS_OF
    )
    right = build_return_report(
        tuple(reversed(memberships)),
        tuple(reversed(returns)),
        formation_date=FORMATION,
        period_end=END,
        evaluation_as_of=AS_OF,
    )
    assert left == right


def test_tampered_report_fails_replay() -> None:
    memberships = (membership("A"),)
    returns = (period_return("A"),)
    report = build_return_report(
        memberships, returns, formation_date=FORMATION, period_end=END, evaluation_as_of=AS_OF
    )
    assert not verify_return_report(
        replace(report, portfolio_return="9.00000000"), memberships, returns
    )
