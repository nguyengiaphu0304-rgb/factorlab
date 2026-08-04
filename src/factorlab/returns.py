"""Effective-dated universe selection and honest one-period return evaluation."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, datetime
from decimal import Decimal, localcontext
from itertools import pairwise
from typing import Final

from factorlab.canonical import sha256
from factorlab.models import ValidationError, normalized_id, positive_decimal, utc

RETURN_REPORT_SCHEMA: Final = "factorlab.return-report.v1"
MAX_MEMBERSHIPS: Final = 100_000
MAX_RETURNS: Final = 100_000


def _bounded_decimal(value: Decimal, *, field: str) -> Decimal:
    if not value.is_finite() or value < Decimal("-1") or value > Decimal("100"):
        raise ValidationError(f"{field} must be finite and within [-1, 100]")
    exponent = value.as_tuple().exponent
    if not isinstance(exponent, int) or max(0, -exponent) > 8:
        raise ValidationError(f"{field} exceeds 8 decimal places")
    return value


@dataclass(frozen=True, slots=True)
class UniverseMembership:
    """A half-open membership interval known at a specific instant."""

    security_id: str
    effective_from: date
    effective_to: date | None
    announced_at: datetime

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "security_id", normalized_id(self.security_id, field="security_id")
        )
        if self.effective_to is not None and self.effective_to <= self.effective_from:
            raise ValidationError("effective_to must be after effective_from")
        object.__setattr__(self, "announced_at", utc(self.announced_at, field="announced_at"))


@dataclass(frozen=True, slots=True)
class PeriodReturn:
    """One security's terminal evidence for a fixed holding period."""

    security_id: str
    period_start: date
    period_end: date
    available_at: datetime
    start_price: Decimal
    end_price: Decimal | None
    cash_dividend: Decimal = Decimal("0")
    split_factor: Decimal = Decimal("1")
    delisting_return: Decimal | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "security_id", normalized_id(self.security_id, field="security_id")
        )
        if self.period_end <= self.period_start:
            raise ValidationError("period_end must be after period_start")
        object.__setattr__(self, "available_at", utc(self.available_at, field="available_at"))
        object.__setattr__(
            self, "start_price", positive_decimal(self.start_price, field="start_price")
        )
        object.__setattr__(self, "end_price", positive_decimal(self.end_price, field="end_price"))
        if not self.cash_dividend.is_finite() or self.cash_dividend < 0:
            raise ValidationError("cash_dividend must be finite and non-negative")
        object.__setattr__(
            self, "split_factor", positive_decimal(self.split_factor, field="split_factor")
        )
        if self.delisting_return is not None:
            object.__setattr__(
                self,
                "delisting_return",
                _bounded_decimal(self.delisting_return, field="delisting_return"),
            )
        if self.end_price is not None and self.delisting_return is not None:
            raise ValidationError("end_price and delisting_return are mutually exclusive")


@dataclass(frozen=True, slots=True)
class SecurityReturn:
    """Canonical terminal return included in a complete portfolio."""

    security_id: str
    return_value: str
    terminal_state: str


@dataclass(frozen=True, slots=True)
class MissingReturn:
    """An eligible constituent without usable terminal evidence."""

    security_id: str
    reason: str


@dataclass(frozen=True, slots=True)
class ReturnReport:
    """Point-in-time return artifact that refuses biased partial averages."""

    schema_version: str
    formation_date: str
    period_end: str
    evaluation_as_of: str
    membership_sha256: str
    returns_sha256: str
    policy_sha256: str
    constituent_count: int
    observed_count: int
    missing_count: int
    portfolio_return: str | None
    evidence_status: str
    security_returns: tuple[SecurityReturn, ...]
    missing_returns: tuple[MissingReturn, ...]
    report_sha256: str


def _membership_key(item: UniverseMembership) -> tuple[str, date, date, datetime]:
    return (item.security_id, item.effective_from, item.effective_to or date.max, item.announced_at)


def _return_key(item: PeriodReturn) -> tuple[str, date, date, datetime]:
    return (item.security_id, item.period_start, item.period_end, item.available_at)


def _validate_memberships(memberships: tuple[UniverseMembership, ...]) -> None:
    if len(memberships) > MAX_MEMBERSHIPS:
        raise ValidationError("membership budget exceeded")
    grouped: dict[str, list[UniverseMembership]] = {}
    for item in memberships:
        grouped.setdefault(item.security_id, []).append(item)
    for items in grouped.values():
        ordered = sorted(items, key=lambda item: item.effective_from)
        for left, right in pairwise(ordered):
            if left.effective_to is None or left.effective_to > right.effective_from:
                raise ValidationError("overlapping membership intervals")


def _constituents(
    memberships: tuple[UniverseMembership, ...], formation: date, as_of: datetime
) -> tuple[str, ...]:
    _validate_memberships(memberships)
    selected = {
        item.security_id
        for item in memberships
        if item.announced_at <= as_of
        and item.effective_from <= formation
        and (item.effective_to is None or formation < item.effective_to)
    }
    return tuple(sorted(selected))


def _calculate_return(item: PeriodReturn) -> tuple[Decimal | None, str]:
    if item.delisting_return is not None:
        return item.delisting_return, "delisted"
    if item.end_price is None:
        return None, "missing_terminal"
    with localcontext() as context:
        context.prec = 34
        value = ((item.end_price * item.split_factor) + item.cash_dividend) / item.start_price - 1
    return value, "observed"


def _report_payload(report: ReturnReport) -> dict[str, object]:
    return {
        field: getattr(report, field)
        for field in report.__dataclass_fields__
        if field != "report_sha256"
    }


def build_return_report(
    memberships: tuple[UniverseMembership, ...],
    returns: tuple[PeriodReturn, ...],
    *,
    formation_date: date,
    period_end: date,
    evaluation_as_of: datetime,
) -> ReturnReport:
    """Evaluate a complete equal-weight period or return insufficient evidence."""
    as_of = utc(evaluation_as_of, field="evaluation_as_of")
    if period_end <= formation_date:
        raise ValidationError("period_end must be after formation_date")
    if len(returns) > MAX_RETURNS:
        raise ValidationError("return budget exceeded")
    constituents = _constituents(memberships, formation_date, as_of)
    selected: dict[str, PeriodReturn] = {}
    identities: set[tuple[str, date, date, datetime]] = set()
    for item in returns:
        identity = _return_key(item)
        if identity in identities:
            raise ValidationError("duplicate return identity")
        identities.add(identity)
        if item.period_start != formation_date or item.period_end != period_end:
            continue
        if item.available_at <= as_of:
            current = selected.get(item.security_id)
            if current is None or item.available_at > current.available_at:
                selected[item.security_id] = item
    included: list[SecurityReturn] = []
    missing: list[MissingReturn] = []
    values: list[Decimal] = []
    for security_id in constituents:
        selected_item = selected.get(security_id)
        if selected_item is None:
            missing.append(MissingReturn(security_id, "no_available_record"))
            continue
        value, terminal_state = _calculate_return(selected_item)
        if value is None:
            missing.append(MissingReturn(security_id, terminal_state))
            continue
        values.append(value)
        included.append(
            SecurityReturn(
                security_id, format(value.quantize(Decimal("0.00000001")), "f"), terminal_state
            )
        )
    portfolio_return: str | None = None
    if constituents and not missing:
        with localcontext() as context:
            context.prec = 34
            average = sum(values, Decimal("0")) / Decimal(len(constituents))
        portfolio_return = format(average.quantize(Decimal("0.00000001")), "f")
    report = ReturnReport(
        schema_version=RETURN_REPORT_SCHEMA,
        formation_date=formation_date.isoformat(),
        period_end=period_end.isoformat(),
        evaluation_as_of=as_of.isoformat().replace("+00:00", "Z"),
        membership_sha256=sha256(tuple(sorted(memberships, key=_membership_key))),
        returns_sha256=sha256(tuple(sorted(returns, key=_return_key))),
        policy_sha256=sha256({"missing": "fail_closed", "weighting": "equal", "version": 1}),
        constituent_count=len(constituents),
        observed_count=len(included),
        missing_count=len(missing),
        portfolio_return=portfolio_return,
        evidence_status="complete" if portfolio_return is not None else "insufficient_evidence",
        security_returns=tuple(included),
        missing_returns=tuple(missing),
        report_sha256="",
    )
    return replace(report, report_sha256=sha256(_report_payload(report)))


def verify_return_report(
    report: ReturnReport,
    memberships: tuple[UniverseMembership, ...],
    returns: tuple[PeriodReturn, ...],
) -> bool:
    """Independently reconstruct every public field."""
    rebuilt = build_return_report(
        memberships,
        returns,
        formation_date=date.fromisoformat(report.formation_date),
        period_end=date.fromisoformat(report.period_end),
        evaluation_as_of=datetime.fromisoformat(report.evaluation_as_of),
    )
    return rebuilt == report
