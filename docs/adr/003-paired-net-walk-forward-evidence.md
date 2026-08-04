# ADR-003: Pair net walk-forward outcomes with same-period benchmarks

Status: accepted

## Decision

Every evaluation fold must preserve distinct gross return, turnover, linear transaction cost, net return,
same-period benchmark return and net excess return. Features must be available before the decision cutoff;
training data must clear a positive embargo; holding periods cannot overlap. Only complete v0.2 constituent
denominators enter evaluation. The default evidence threshold is 30 folds, and all configured cost scenarios
are reported. Seeded bootstrap indices derive from SHA-256 so the interval is portable across Python versions.

## Consequences

FactorLab cannot create an attractive aggregate by dropping a missing constituent, an inconvenient fold, an
exit cost or a weak cost scenario. Results require more explicit inputs and remain synthetic research evidence.
The interval does not model serial dependence, selection, multiple testing, market impact or economic validity;
those remain documented residual risks rather than claims hidden behind reproducibility.
