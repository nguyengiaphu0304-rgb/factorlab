"""Purged walk-forward evaluation with explicit costs and paired evidence."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal, localcontext
from typing import Final

from factorlab.canonical import sha256
from factorlab.models import ValidationError, normalized_id, utc
from factorlab.returns import ReturnReport

EVALUATION_REPORT_SCHEMA: Final = "factorlab.evaluation-report.v1"
MAX_FOLDS: Final = 1_000
MAX_BOOTSTRAP_DRAWS: Final = 1_000_000
QUANTUM: Final = Decimal("0.00000001")


def _bounded_return(value: Decimal, *, field: str) -> Decimal:
    if not value.is_finite() or value < Decimal("-1") or value > Decimal("100"):
        raise ValidationError(f"{field} must be finite and within [-1, 100]")
    exponent = value.as_tuple().exponent
    if not isinstance(exponent, int) or max(0, -exponent) > 8:
        raise ValidationError(f"{field} exceeds 8 decimal places")
    return value


def _decimal_text(value: Decimal) -> str:
    return format(value.quantize(QUANTUM), "f")


@dataclass(frozen=True, slots=True)
class BenchmarkReturn:
    """A benchmark observation for exactly one holding period."""

    benchmark_id: str
    period_start: date
    period_end: date
    available_at: datetime
    return_value: Decimal

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "benchmark_id", normalized_id(self.benchmark_id, field="benchmark_id")
        )
        if self.period_end <= self.period_start:
            raise ValidationError("benchmark period_end must be after period_start")
        object.__setattr__(self, "available_at", utc(self.available_at, field="available_at"))
        object.__setattr__(
            self, "return_value", _bounded_return(self.return_value, field="benchmark_return")
        )


@dataclass(frozen=True, slots=True)
class WalkForwardFold:
    """One expanding-window decision and its paired out-of-sample outcomes."""

    fold_id: str
    training_start: date
    training_end: date
    decision_at: datetime
    feature_available_at: datetime
    holding_start: date
    holding_end: date
    portfolio_report: ReturnReport
    benchmark: BenchmarkReturn

    def __post_init__(self) -> None:
        object.__setattr__(self, "fold_id", normalized_id(self.fold_id, field="fold_id"))
        if self.training_end < self.training_start:
            raise ValidationError("training_end must not precede training_start")
        if self.holding_end <= self.holding_start:
            raise ValidationError("holding_end must be after holding_start")
        object.__setattr__(self, "decision_at", utc(self.decision_at, field="decision_at"))
        object.__setattr__(
            self,
            "feature_available_at",
            utc(self.feature_available_at, field="feature_available_at"),
        )


@dataclass(frozen=True, slots=True)
class EvaluationPolicy:
    """Versioned assumptions that materially affect reported net evidence."""

    formation_lag_days: int = 1
    embargo_days: int = 1
    transaction_cost_bps: int = 10
    sensitivity_cost_bps: tuple[int, ...] = (0, 10, 25)
    minimum_folds: int = 30
    bootstrap_samples: int = 1_000
    bootstrap_seed: int = 20260804
    confidence_bps: int = 9_500
    liquidate_final: bool = True

    def __post_init__(self) -> None:
        if self.formation_lag_days < 1:
            raise ValidationError("formation_lag_days must be positive")
        if self.embargo_days < 1:
            raise ValidationError("embargo_days must be positive")
        if self.transaction_cost_bps < 0 or self.transaction_cost_bps > 100_000:
            raise ValidationError("transaction_cost_bps must be within [0, 100000]")
        if not self.sensitivity_cost_bps:
            raise ValidationError("sensitivity_cost_bps must not be empty")
        if tuple(sorted(set(self.sensitivity_cost_bps))) != self.sensitivity_cost_bps:
            raise ValidationError("sensitivity_cost_bps must be unique and sorted")
        if any(value < 0 or value > 100_000 for value in self.sensitivity_cost_bps):
            raise ValidationError("sensitivity cost must be within [0, 100000]")
        if self.transaction_cost_bps not in self.sensitivity_cost_bps:
            raise ValidationError("sensitivity costs must include transaction_cost_bps")
        if self.minimum_folds < 2 or self.minimum_folds > MAX_FOLDS:
            raise ValidationError("minimum_folds must be within [2, 1000]")
        if self.bootstrap_samples < 100 or self.bootstrap_samples > 100_000:
            raise ValidationError("bootstrap_samples must be within [100, 100000]")
        if self.bootstrap_samples * self.minimum_folds > MAX_BOOTSTRAP_DRAWS:
            raise ValidationError("minimum bootstrap draw budget exceeded")
        if self.bootstrap_seed < 0 or self.bootstrap_seed > 2**63 - 1:
            raise ValidationError("bootstrap_seed must be a non-negative signed 64-bit integer")
        if self.confidence_bps < 5_000 or self.confidence_bps > 9_999:
            raise ValidationError("confidence_bps must be within [5000, 9999]")


@dataclass(frozen=True, slots=True)
class FoldResult:
    fold_id: str
    period_start: str
    period_end: str
    constituent_count: int
    turnover: str
    gross_return: str
    transaction_cost: str
    net_return: str
    benchmark_return: str
    net_excess_return: str


@dataclass(frozen=True, slots=True)
class CostSensitivity:
    cost_bps: int
    mean_net_return: str
    mean_net_excess_return: str


@dataclass(frozen=True, slots=True)
class EvaluationReport:
    schema_version: str
    fold_count: int
    evidence_status: str
    folds_sha256: str
    policy_sha256: str
    benchmark_sha256: str
    mean_gross_return: str | None
    mean_net_return: str | None
    mean_benchmark_return: str | None
    mean_net_excess_return: str | None
    uncertainty_lower: str | None
    uncertainty_upper: str | None
    confidence_bps: int
    fold_results: tuple[FoldResult, ...]
    sensitivity: tuple[CostSensitivity, ...]
    report_sha256: str


def _fold_key(fold: WalkForwardFold) -> tuple[date, date, str]:
    return (fold.holding_start, fold.holding_end, fold.fold_id)


def _weights(report: ReturnReport) -> dict[str, Decimal]:
    if report.evidence_status != "complete" or report.portfolio_return is None:
        raise ValidationError("every fold requires a complete portfolio return report")
    return_payload = {
        field: getattr(report, field)
        for field in report.__dataclass_fields__
        if field != "report_sha256"
    }
    if sha256(return_payload) != report.report_sha256:
        raise ValidationError("portfolio return report checksum mismatch")
    if report.constituent_count < 1 or report.observed_count != report.constituent_count:
        raise ValidationError("portfolio denominator is incomplete")
    if report.missing_count or report.missing_returns:
        raise ValidationError("portfolio report contains missing returns")
    identifiers = [item.security_id for item in report.security_returns]
    if len(set(identifiers)) != report.constituent_count:
        raise ValidationError("portfolio report contains duplicate or missing constituents")
    weight = Decimal(1) / Decimal(report.constituent_count)
    return {identifier: weight for identifier in identifiers}


def _validate_fold(fold: WalkForwardFold, policy: EvaluationPolicy) -> None:
    decision_date = fold.decision_at.date()
    if fold.feature_available_at > fold.decision_at:
        raise ValidationError("feature availability exceeds decision cutoff")
    if decision_date + timedelta(days=policy.formation_lag_days) > fold.holding_start:
        raise ValidationError("formation lag is not satisfied")
    if fold.training_end + timedelta(days=policy.embargo_days) >= fold.holding_start:
        raise ValidationError("training window violates purge/embargo boundary")
    report = fold.portfolio_report
    if date.fromisoformat(report.formation_date) != fold.holding_start:
        raise ValidationError("portfolio period_start does not match fold")
    if date.fromisoformat(report.period_end) != fold.holding_end:
        raise ValidationError("portfolio period_end does not match fold")
    evaluation_as_of = utc(
        datetime.fromisoformat(report.evaluation_as_of), field="evaluation_as_of"
    )
    if evaluation_as_of < datetime.combine(fold.holding_end, time.min, tzinfo=UTC):
        raise ValidationError("portfolio report predates holding period end")
    benchmark = fold.benchmark
    if benchmark.period_start != fold.holding_start or benchmark.period_end != fold.holding_end:
        raise ValidationError("benchmark period does not match fold")
    if benchmark.available_at > evaluation_as_of:
        raise ValidationError("benchmark was unavailable at evaluation cutoff")
    _weights(report)


def _validate_sequence(folds: tuple[WalkForwardFold, ...], policy: EvaluationPolicy) -> None:
    if not folds or len(folds) > MAX_FOLDS:
        raise ValidationError("fold count must be within [1, 1000]")
    ordered = sorted(folds, key=_fold_key)
    if list(folds) != ordered:
        raise ValidationError("folds must be ordered by holding period")
    if len({fold.fold_id for fold in folds}) != len(folds):
        raise ValidationError("duplicate fold_id")
    training_start = folds[0].training_start
    previous: WalkForwardFold | None = None
    for fold in folds:
        _validate_fold(fold, policy)
        if fold.training_start != training_start:
            raise ValidationError("training window must be expanding from one fixed start")
        if previous is not None:
            if fold.training_end <= previous.training_end:
                raise ValidationError("training_end must expand across folds")
            if fold.holding_start < previous.holding_end:
                raise ValidationError("holding periods must not overlap")
        previous = fold
    if policy.bootstrap_samples * len(folds) > MAX_BOOTSTRAP_DRAWS:
        raise ValidationError("bootstrap draw budget exceeded")


def _turnover(previous: dict[str, Decimal], current: dict[str, Decimal]) -> Decimal:
    if not previous:
        return Decimal(1)
    identifiers = set(previous) | set(current)
    changed_weight = sum(
        (abs(current.get(key, Decimal(0)) - previous.get(key, Decimal(0))) for key in identifiers),
        Decimal(0),
    )
    return changed_weight / Decimal(2)


def _cost(turnover: Decimal, cost_bps: int) -> Decimal:
    return turnover * Decimal(cost_bps) / Decimal(10_000)


def _mean(values: list[Decimal]) -> Decimal:
    with localcontext() as context:
        context.prec = 34
        return sum(values, Decimal(0)) / Decimal(len(values))


def _bootstrap_interval(
    values: list[Decimal], *, samples: int, seed: int, confidence_bps: int
) -> tuple[Decimal, Decimal]:
    means: list[Decimal] = []
    for sample in range(samples):
        selected: list[Decimal] = []
        for draw in range(len(values)):
            digest = hashlib.sha256(f"{seed}:{sample}:{draw}".encode()).digest()
            selected.append(values[int.from_bytes(digest[:8], "big") % len(values)])
        means.append(_mean(selected))
    means.sort()
    tail_bps = (10_000 - confidence_bps) // 2
    lower_index = (tail_bps * (samples - 1)) // 10_000
    upper_index = ((10_000 - tail_bps) * (samples - 1)) // 10_000
    return means[lower_index], means[upper_index]


def _payload(report: EvaluationReport) -> dict[str, object]:
    return {
        field: getattr(report, field)
        for field in report.__dataclass_fields__
        if field != "report_sha256"
    }


def build_evaluation_report(
    folds: tuple[WalkForwardFold, ...], *, policy: EvaluationPolicy
) -> EvaluationReport:
    """Build paired, cost-aware evidence without silently dropping any fold."""
    _validate_sequence(folds, policy)
    results: list[FoldResult] = []
    gross_values: list[Decimal] = []
    benchmark_values: list[Decimal] = []
    turnovers: list[Decimal] = []
    previous: dict[str, Decimal] = {}
    for index, fold in enumerate(folds):
        current = _weights(fold.portfolio_report)
        turnover = _turnover(previous, current)
        if policy.liquidate_final and index == len(folds) - 1:
            turnover += Decimal(1)
        gross = Decimal(fold.portfolio_report.portfolio_return or "0")
        benchmark = fold.benchmark.return_value
        cost = _cost(turnover, policy.transaction_cost_bps)
        net = gross - cost
        results.append(
            FoldResult(
                fold.fold_id,
                fold.holding_start.isoformat(),
                fold.holding_end.isoformat(),
                fold.portfolio_report.constituent_count,
                _decimal_text(turnover),
                _decimal_text(gross),
                _decimal_text(cost),
                _decimal_text(net),
                _decimal_text(benchmark),
                _decimal_text(net - benchmark),
            )
        )
        gross_values.append(gross)
        benchmark_values.append(benchmark)
        turnovers.append(turnover)
        previous = current
    complete = len(folds) >= policy.minimum_folds
    mean_gross = _mean(gross_values)
    mean_benchmark = _mean(benchmark_values)
    sensitivity: list[CostSensitivity] = []
    for cost_bps in policy.sensitivity_cost_bps:
        net_values = [
            gross - _cost(turnover, cost_bps)
            for gross, turnover in zip(gross_values, turnovers, strict=True)
        ]
        excess_values = [
            net - benchmark for net, benchmark in zip(net_values, benchmark_values, strict=True)
        ]
        sensitivity.append(
            CostSensitivity(
                cost_bps,
                _decimal_text(_mean(net_values)),
                _decimal_text(_mean(excess_values)),
            )
        )
    primary = next(item for item in sensitivity if item.cost_bps == policy.transaction_cost_bps)
    lower: str | None = None
    upper: str | None = None
    if complete:
        primary_excess = [Decimal(item.net_excess_return) for item in results]
        lower_value, upper_value = _bootstrap_interval(
            primary_excess,
            samples=policy.bootstrap_samples,
            seed=policy.bootstrap_seed,
            confidence_bps=policy.confidence_bps,
        )
        lower, upper = _decimal_text(lower_value), _decimal_text(upper_value)
    ordered_folds = tuple(sorted(folds, key=_fold_key))
    report = EvaluationReport(
        schema_version=EVALUATION_REPORT_SCHEMA,
        fold_count=len(folds),
        evidence_status="complete" if complete else "insufficient_evidence",
        folds_sha256=sha256(ordered_folds),
        policy_sha256=sha256(policy),
        benchmark_sha256=sha256(tuple(fold.benchmark for fold in ordered_folds)),
        mean_gross_return=_decimal_text(mean_gross) if complete else None,
        mean_net_return=primary.mean_net_return if complete else None,
        mean_benchmark_return=_decimal_text(mean_benchmark) if complete else None,
        mean_net_excess_return=primary.mean_net_excess_return if complete else None,
        uncertainty_lower=lower,
        uncertainty_upper=upper,
        confidence_bps=policy.confidence_bps,
        fold_results=tuple(results),
        sensitivity=tuple(sensitivity),
        report_sha256="",
    )
    return replace(report, report_sha256=sha256(_payload(report)))


def verify_evaluation_report(
    report: EvaluationReport,
    folds: tuple[WalkForwardFold, ...],
    *,
    policy: EvaluationPolicy,
) -> bool:
    """Independently reconstruct every public field."""
    return build_evaluation_report(folds, policy=policy) == report
