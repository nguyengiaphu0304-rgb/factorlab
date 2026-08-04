from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

from factorlab.canonical import canonical_bytes
from factorlab.engine import build_report, verify_report
from factorlab.io import read_dataset


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture", type=Path, default=Path("fixtures/point_in_time.json"))
    parser.add_argument("--output", type=Path, default=Path("evidence/demo-report.json"))
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    provenance, observations = read_dataset(args.fixture)
    report = build_report(
        provenance,
        observations,
        as_of=datetime.fromisoformat("2026-01-10T00:00:00+00:00"),
    )
    if not verify_report(report, provenance, observations):
        raise SystemExit("independent replay failed")
    expected = canonical_bytes(report)
    if args.verify:
        if args.output.read_bytes() != expected:
            raise SystemExit("checked evidence differs")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(expected)


if __name__ == "__main__":
    main()
