import argparse
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from factorlab.canonical import canonical_bytes
from factorlab.evaluation import (
    BenchmarkReturn,
    EvaluationPolicy,
    WalkForwardFold,
    build_evaluation_report,
    verify_evaluation_report,
)
from factorlab.returns import PeriodReturn, ReturnReport, UniverseMembership, build_return_report

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "evaluation-report.json"


def return_report(
    start: date, end: date, securities: tuple[str, ...], end_prices: tuple[str, ...]
) -> ReturnReport:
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


def fold(
    fold_id: str,
    start: date,
    end: date,
    securities: tuple[str, ...],
    end_prices: tuple[str, ...],
    benchmark: str,
) -> WalkForwardFold:
    return WalkForwardFold(
        fold_id,
        date(2020, 1, 1),
        start - timedelta(days=2),
        datetime.combine(start - timedelta(days=1), datetime.min.time(), tzinfo=UTC),
        datetime.combine(start - timedelta(days=1), datetime.min.time(), tzinfo=UTC),
        start,
        end,
        return_report(start, end, securities, end_prices),
        BenchmarkReturn(
            "SYNTH-BENCHMARK",
            start,
            end,
            datetime.combine(end + timedelta(days=1), datetime.min.time(), tzinfo=UTC),
            Decimal(benchmark),
        ),
    )


def inputs() -> tuple[tuple[WalkForwardFold, ...], EvaluationPolicy]:
    universe_cycle = (("A", "B"), ("B", "C"), ("A", "C"))
    folds_list: list[WalkForwardFold] = []
    first_start = date(2023, 1, 1)
    for index in range(30):
        start = first_start + timedelta(days=30 * index)
        end = start + timedelta(days=30)
        securities = universe_cycle[index % len(universe_cycle)]
        first_price = str(98 + (index * 7) % 11)
        second_price = str(97 + (index * 5) % 13)
        benchmark = format(Decimal((index % 5) - 2) / Decimal(100), "f")
        folds_list.append(
            fold(
                f"FOLD-{index + 1:03d}",
                start,
                end,
                securities,
                (first_price, second_price),
                benchmark,
            )
        )
    folds = tuple(folds_list)
    return folds, EvaluationPolicy(bootstrap_samples=1_000, bootstrap_seed=20260804)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=EVIDENCE)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    folds, policy = inputs()
    report = build_evaluation_report(folds, policy=policy)
    if not verify_evaluation_report(report, folds, policy=policy):
        raise SystemExit("independent evaluation replay failed")
    generated = canonical_bytes(report)
    if args.verify:
        if args.output.read_bytes() != generated:
            raise SystemExit("checked evaluation evidence differs")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(generated)
    print(
        f"status={report.evidence_status} folds={report.fold_count} "
        f"report_sha256={report.report_sha256}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
