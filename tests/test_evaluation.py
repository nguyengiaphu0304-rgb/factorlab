from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest

from factorlab.evaluation import (
    BenchmarkReturn,
    EvaluationPolicy,
    WalkForwardFold,
    build_evaluation_report,
    verify_evaluation_report,
)
from factorlab.models import ValidationError
from factorlab.returns import PeriodReturn, UniverseMembership, build_return_report


def _return_report(
    start: date, end: date, securities: tuple[str, ...], end_prices: tuple[str, ...]
):
    memberships = tuple(
        UniverseMembership(
            security,
            date(2020, 1, 1),
            None,
            datetime(2020, 1, 1, tzinfo=UTC),
        )
        for security in securities
    )
    returns = tuple(
        PeriodReturn(
            security,
            start,
            end,
            datetime.combine(end + timedelta(days=1), datetime.min.time(), tzinfo=UTC),
            Decimal("100"),
            Decimal(end_price),
        )
        for security, end_price in zip(securities, end_prices, strict=True)
    )
    return build_return_report(
        memberships,
        returns,
        formation_date=start,
        period_end=end,
        evaluation_as_of=datetime.combine(end + timedelta(days=2), datetime.min.time(), tzinfo=UTC),
    )


def _fold(
    fold_id: str,
    start: date,
    end: date,
    securities: tuple[str, ...],
    end_prices: tuple[str, ...],
    benchmark: str,
) -> WalkForwardFold:
    report = _return_report(start, end, securities, end_prices)
    return WalkForwardFold(
        fold_id,
        date(2024, 1, 1),
        start - timedelta(days=2),
        datetime.combine(start - timedelta(days=1), datetime.min.time(), tzinfo=UTC),
        datetime.combine(start - timedelta(days=1), datetime.min.time(), tzinfo=UTC),
        start,
        end,
        report,
        BenchmarkReturn(
            "SYNTH-BENCHMARK",
            start,
            end,
            datetime.combine(end + timedelta(days=1), datetime.min.time(), tzinfo=UTC),
            Decimal(benchmark),
        ),
    )


def folds() -> tuple[WalkForwardFold, ...]:
    return (
        _fold(
            "FOLD-1",
            date(2026, 1, 1),
            date(2026, 2, 1),
            ("A", "B"),
            ("110", "100"),
            "0.04",
        ),
        _fold(
            "FOLD-2",
            date(2026, 2, 1),
            date(2026, 3, 1),
            ("B", "C"),
            ("90", "120"),
            "0.03",
        ),
        _fold(
            "FOLD-3",
            date(2026, 3, 1),
            date(2026, 4, 1),
            ("B", "C"),
            ("105", "105"),
            "0.02",
        ),
    )


def policy(**changes: object) -> EvaluationPolicy:
    return replace(
        EvaluationPolicy(minimum_folds=3, bootstrap_samples=200, bootstrap_seed=7),
        **changes,
    )


def test_complete_walk_forward_keeps_gross_cost_net_benchmark_and_excess() -> None:
    report = build_evaluation_report(folds(), policy=policy())
    assert report.evidence_status == "complete"
    assert [item.turnover for item in report.fold_results] == [
        "1.00000000",
        "0.50000000",
        "1.00000000",
    ]
    assert report.fold_results[0].gross_return == "0.05000000"
    assert report.fold_results[0].transaction_cost == "0.00100000"
    assert report.mean_gross_return is not None
    assert report.mean_net_return is not None
    assert report.mean_benchmark_return == "0.03000000"
    assert report.mean_net_excess_return is not None
    assert report.uncertainty_lower is not None
    assert report.uncertainty_upper is not None
    assert verify_evaluation_report(report, folds(), policy=policy())


def test_sensitivity_reports_every_declared_cost_without_selecting_one() -> None:
    report = build_evaluation_report(folds(), policy=policy())
    assert [item.cost_bps for item in report.sensitivity] == [0, 10, 25]
    assert Decimal(report.sensitivity[0].mean_net_return) > Decimal(
        report.sensitivity[-1].mean_net_return
    )


def test_too_few_folds_retains_rows_but_withholds_aggregate_claims() -> None:
    report = build_evaluation_report(folds()[:2], policy=policy())
    assert report.evidence_status == "insufficient_evidence"
    assert len(report.fold_results) == 2
    assert report.mean_net_excess_return is None
    assert report.uncertainty_lower is None


def test_incomplete_constituent_denominator_fails_closed() -> None:
    item = folds()[0]
    incomplete = replace(
        item.portfolio_report,
        evidence_status="insufficient_evidence",
        portfolio_return=None,
    )
    with pytest.raises(ValidationError, match="complete portfolio"):
        build_evaluation_report((replace(item, portfolio_report=incomplete),), policy=policy())


def test_tampered_complete_return_report_fails_closed() -> None:
    item = folds()[0]
    tampered = replace(item.portfolio_report, portfolio_return="0.99000000")
    with pytest.raises(ValidationError, match="checksum mismatch"):
        build_evaluation_report((replace(item, portfolio_report=tampered),), policy=policy())


def test_future_available_feature_fails() -> None:
    item = folds()[0]
    with pytest.raises(ValidationError, match="feature availability"):
        build_evaluation_report(
            (replace(item, feature_available_at=item.decision_at + timedelta(seconds=1)),),
            policy=policy(),
        )


def test_formation_lag_and_embargo_fail_closed() -> None:
    item = folds()[0]
    with pytest.raises(ValidationError, match="formation lag"):
        build_evaluation_report(
            (replace(item, decision_at=datetime(2026, 1, 1, tzinfo=UTC)),), policy=policy()
        )
    with pytest.raises(ValidationError, match="embargo"):
        build_evaluation_report(
            (replace(item, training_end=item.holding_start - timedelta(days=1)),),
            policy=policy(),
        )


def test_overlapping_or_out_of_order_holding_periods_fail() -> None:
    ordered = folds()
    with pytest.raises(ValidationError, match="ordered"):
        build_evaluation_report(tuple(reversed(ordered)), policy=policy())
    overlap = _fold(
        "FOLD-2",
        date(2026, 1, 15),
        date(2026, 3, 1),
        ("B", "C"),
        ("90", "120"),
        "0.03",
    )
    with pytest.raises(ValidationError, match="overlap"):
        build_evaluation_report((ordered[0], overlap), policy=policy())


def test_training_window_must_expand_from_fixed_origin() -> None:
    ordered = folds()
    changed = replace(ordered[1], training_start=date(2024, 2, 1))
    with pytest.raises(ValidationError, match="fixed start"):
        build_evaluation_report((ordered[0], changed), policy=policy())


def test_benchmark_period_and_availability_are_checked() -> None:
    item = folds()[0]
    mismatch = replace(item.benchmark, period_end=item.holding_end + timedelta(days=1))
    with pytest.raises(ValidationError, match="benchmark period"):
        build_evaluation_report((replace(item, benchmark=mismatch),), policy=policy())
    late = replace(
        item.benchmark,
        available_at=datetime(2026, 2, 4, tzinfo=UTC),
    )
    with pytest.raises(ValidationError, match="benchmark was unavailable"):
        build_evaluation_report((replace(item, benchmark=late),), policy=policy())


def test_duplicate_fold_id_fails() -> None:
    ordered = folds()
    with pytest.raises(ValidationError, match="duplicate fold_id"):
        build_evaluation_report(
            (ordered[0], replace(ordered[1], fold_id=ordered[0].fold_id)), policy=policy()
        )


def test_policy_rejects_malformed_cost_and_bootstrap_settings() -> None:
    with pytest.raises(ValidationError, match="include transaction"):
        policy(sensitivity_cost_bps=(0, 25))
    with pytest.raises(ValidationError, match="bootstrap_samples"):
        policy(bootstrap_samples=99)
    with pytest.raises(ValidationError, match="formation_lag"):
        policy(formation_lag_days=0)


def test_seeded_interval_is_byte_stable() -> None:
    left = build_evaluation_report(folds(), policy=policy())
    right = build_evaluation_report(folds(), policy=policy())
    assert left == right


def test_tampered_report_fails_independent_replay() -> None:
    report = build_evaluation_report(folds(), policy=policy())
    assert not verify_evaluation_report(
        replace(report, mean_net_return="99.00000000"), folds(), policy=policy()
    )
