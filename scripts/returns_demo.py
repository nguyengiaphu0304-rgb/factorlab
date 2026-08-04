from __future__ import annotations

import argparse
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

from factorlab.canonical import canonical_bytes
from factorlab.returns import PeriodReturn, UniverseMembership, build_return_report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("evidence/returns-report.json"))
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    memberships = (
        *(
            UniverseMembership(name, date(2025, 1, 1), None, datetime(2025, 1, 1, tzinfo=UTC))
            for name in ("DIVIDEND", "MISSING", "SPLIT", "TERMINAL")
        ),
        UniverseMembership(
            "FUTURE_ANNOUNCED",
            date(2025, 1, 1),
            None,
            datetime(2026, 3, 3, tzinfo=UTC),
        ),
    )
    start, end = date(2026, 1, 31), date(2026, 2, 28)
    available = datetime(2026, 3, 1, tzinfo=UTC)
    returns = (
        PeriodReturn("DIVIDEND", start, end, available, Decimal("10"), Decimal("10"), Decimal("1")),
        PeriodReturn("MISSING", start, end, available, Decimal("10"), None),
        PeriodReturn(
            "SPLIT", start, end, available, Decimal("10"), Decimal("5"), split_factor=Decimal("2")
        ),
        PeriodReturn(
            "TERMINAL",
            start,
            end,
            available,
            Decimal("10"),
            None,
            delisting_return=Decimal("-1"),
        ),
    )
    report = build_return_report(
        memberships,
        returns,
        formation_date=start,
        period_end=end,
        evaluation_as_of=datetime(2026, 3, 2, tzinfo=UTC),
    )
    expected = canonical_bytes(report)
    if args.verify:
        if args.output.read_bytes() != expected:
            raise SystemExit("checked return evidence differs")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(expected)


if __name__ == "__main__":
    main()
