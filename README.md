# FactorLab

FactorLab is an educational, provenance-first toolkit for point-in-time factor research. The v1.0
foundation builds a cross-sectional book-to-market snapshot using only records that were available
at the requested decision instant. Late restatements cannot rewrite earlier snapshots, missing inputs
remain visible as exclusions, and every canonical report is bound to input and provenance SHA-256.

It is not financial advice, a return backtest, an alpha claim, or production trading software.

Version 1.0 is a reproducible release of the bounded synthetic research core. The package remains
classified as Beta: a stable release artifact is not evidence of production trading readiness.

## Why this is different from a stock screener

A screener describes a current universe. FactorLab studies historical research design: what was known,
when it became knowable, which records were excluded, and whether an evaluation could have leaked future
information. It deliberately does not infer historical returns from present-day constituents.

The return layer selects an effective-dated formation universe using only memberships announced by the
decision cutoff. It models splits, cash dividends, and delisting returns explicitly. If any eligible
constituent lacks terminal evidence, FactorLab returns `insufficient_evidence` instead of averaging only
the survivors.

The evaluation layer adds purged expanding-window folds, explicit formation and embargo lags, equal-weight
turnover, transaction costs, paired benchmark comparison, a seeded bootstrap interval, and all declared
cost sensitivities. A 30-fold project-owned synthetic fixture proves deterministic mechanics; its numbers
are not historical performance or evidence that a factor works.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
pytest
python scripts/demo.py
python scripts/demo.py --verify
python scripts/returns_demo.py --verify
python scripts/evaluation_demo.py --verify
python scripts/release_evidence.py --output-dir evidence/v1.0.0 --verify
python scripts/release_verify.py --output-dir release-artifacts
factorlab fixtures/point_in_time.json --as-of 2026-01-10T00:00:00Z --output report.json
```

The fixture is project-owned CC0 synthetic data. `ALPHA` has a restatement available after the
as-of instant; the checked report correctly uses revision 0. `MISSING` is retained as an explicit
exclusion. Synthetic scores are correctness evidence only.

## Architecture

- `models`: immutable bounded contracts and validation.
- `engine`: as-of selection, exact `Decimal` scoring, ranking, exclusions, and replay.
- `returns`: effective-dated membership, corporate-action arithmetic, delistings, and fail-closed returns.
- `evaluation`: purged folds, turnover/cost accounting, benchmark pairing, uncertainty and sensitivity.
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
python scripts/evaluation_demo.py --verify
python scripts/release_evidence.py --output-dir evidence/v1.0.0 --verify
python scripts/release_verify.py --output-dir release-artifacts
python -m pip check
pip-audit
```

## Limitations

v1.0 implements one factor and deterministic synthetic walk-forward evidence. It does not provide
identifier mapping, exchange calendars, live data adapters, capacity/market-impact models, risk adjustment,
multiple-testing correction, signing, or authenticated provenance. Costs are linear assumptions rather than
liquidity estimates. SHA-256 detects changed bytes but does not authenticate the publisher. Thirty synthetic
folds and a bootstrap interval do not establish validity, representativeness, alpha, or investability.

## Roadmap

- v0.1: point-in-time snapshot, explicit exclusions, canonical lineage.
- v0.2: time-varying universe membership, corporate actions, delisting and missing-return policy.
- v0.3: purged walk-forward portfolios, costs, benchmark comparison, uncertainty and sensitivity (complete).
- v1.0: reproducible release evidence and documented residual-risk review (release candidate complete).

See [`docs/release-demo.md`](docs/release-demo.md) and the
[`v1.0.0 release notes`](docs/releases/v1.0.0.md). Publication is a separate manual gate; the
repository does not claim a public release until the verified tag and attached artifacts resolve.
