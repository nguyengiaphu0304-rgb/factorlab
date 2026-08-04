"""Command-line interface."""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

from factorlab.engine import build_report
from factorlab.io import read_dataset, write_report
from factorlab.models import ValidationError


def main() -> None:
    """Run the bounded offline point-in-time research workflow."""
    parser = argparse.ArgumentParser(description="Build a point-in-time factor report")
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--as-of", required=True)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    try:
        provenance, observations = read_dataset(arguments.dataset)
        report = build_report(
            provenance,
            observations,
            as_of=datetime.fromisoformat(arguments.as_of.replace("Z", "+00:00")),
        )
        write_report(arguments.output, report)
    except (OSError, ValidationError, ValueError) as error:
        print(json.dumps({"status": "error", "error_type": type(error).__name__}))
        raise SystemExit(2) from None
    print(
        json.dumps(
            {
                "status": "ok",
                "eligible_count": report.eligible_count,
                "exclusion_count": report.exclusion_count,
                "evidence_status": report.evidence_status,
                "report_sha256": report.report_sha256,
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
