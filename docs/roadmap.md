# Roadmap

## v0.1 foundation

- Point-in-time observation schema and provenance.
- Leakage-resistant snapshot selection.
- Exact book-to-market ranking and explicit exclusions.
- Canonical replayable evidence and package quality gates.

## v0.2 universe and returns

- Effective-dated membership and identifiers.
- Split/dividend corporate-action policy.
- Delisting returns and missing-return states.
- Recorded permissively licensed adapter boundary.

Implemented in the synthetic core: effective-dated membership, split/dividend arithmetic, delisting outcomes,
fail-closed missing-return policy, canonical lineage, and replay. Live/recorded adapters remain future work.

## v0.3 evaluation

- Purged expanding-window evaluation.
- Formation/holding lags and turnover.
- Transaction costs and capacity sensitivity.
- Benchmark, uncertainty and multiple-testing caveats.

Implemented with explicit calendar-day lags, fail-closed complete folds, equal-weight turnover including
entry/liquidation, linear cost sensitivity, paired benchmark evidence, a deterministic bootstrap interval,
canonical lineage and independent replay. Capacity and multiple-testing correction remain explicit limits.

## v1.0 release

- Reproducible package artifacts and checksums.
- Recovery/support matrix and residual-risk review.
- Publication checklist and verified public release.

Release-candidate implementation is complete. Publication remains gated on an annotated `v1.0.0`
tag at the verified merge commit, a non-prerelease GitHub Release, attachment of the exact CI wheel,
canonical sdist and `SHA256SUMS`, and an independent download/checksum verification.
