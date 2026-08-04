# FactorLab

FactorLab is an educational, provenance-first toolkit for point-in-time factor research. The v0.2
foundation builds a cross-sectional book-to-market snapshot using only records that were available
at the requested decision instant. Late restatements cannot rewrite earlier snapshots, missing inputs
remain visible as exclusions, and every canonical report is bound to input and provenance SHA-256.

It is not financial advice, a return backtest, an alpha claim, or production trading software.

## Why this is different from a stock screener

A screener describes a current universe. FactorLab studies historical research design: what was known,
when it became knowable, which records were excluded, and whether an evaluation could have leaked future
information. It deliberately does not infer historical returns from present-day constituents.

The return layer selects an effective-dated formation universe using only memberships announced by the
decision cutoff. It models splits, cash dividends, and delisting returns explicitly. If any eligible
constituent lacks terminal evidence, FactorLab returns `insufficient_evidence` instead of averaging only
the survivors.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
pytest
python scripts/demo.py
python scripts/demo.py --verify
python scripts/returns_demo.py --verify
factorlab fixtures/point_in_time.json --as-of 2026-01-10T00:00:00Z --output report.json
```

The fixture is project-owned CC0 synthetic data. `ALPHA` has a restatement available after the
as-of instant; the checked report correctly uses revision 0. `MISSING` is retained as an explicit
exclusion. Synthetic scores are correctness evidence only.

## Architecture

- `models`: immutable bounded contracts and validation.
- `engine`: as-of selection, exact `Decimal` scoring, ranking, exclusions, and replay.
- `returns`: effective-dated membership, corporate-action arithmetic, delistings, and fail-closed returns.
- `canonical`: deterministic JSON and SHA-256 lineage.
- `io`: strict bounded JSON parsing and atomic report output.
- `cli`: privacy-safe summaries without raw observations.

See [`docs/architecture.md`](docs/architecture.md), [`docs/methodology.md`](docs/methodology.md),
and [`docs/interview-guide.md`](docs/interview-guide.md) for design trade-offs.

## Verification

```bash
ruff check .
ruff format --check .
mypy src scripts
pytest
python scripts/demo.py --verify
python scripts/returns_demo.py --verify
python -m build
python -m pip check
pip-audit
```

## Limitations

v0.2 implements one factor and a synthetic single-period return boundary. It does not yet provide identifier
mapping, exchange calendars, multi-period compounding, transaction costs, walk-forward portfolio evaluation,
benchmarks, uncertainty intervals, signing, or live data adapters. SHA-256 detects changed bytes but does
not authenticate the publisher. A sufficient fixture count does not establish validity or investability.

## Roadmap

- v0.1: point-in-time snapshot, explicit exclusions, canonical lineage.
- v0.2: time-varying universe membership, corporate actions, delisting and missing-return policy.
- v0.3: purged walk-forward portfolios, costs, benchmark comparison, uncertainty and sensitivity.
- v1.0: reproducible release evidence and documented residual-risk review.
