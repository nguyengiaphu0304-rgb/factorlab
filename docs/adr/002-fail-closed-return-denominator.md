# ADR-002: Fail closed on missing terminal returns

Status: accepted

## Decision

An equal-weight portfolio return is emitted only when every effective-dated formation constituent has a
usable terminal record available by the evaluation cutoff. Delisting returns count as explicit terminal
outcomes. Missing records remain structured evidence and block the aggregate.

## Consequences

FactorLab cannot silently improve results by dropping failed, delisted, suspended, or unavailable names.
This is intentionally stricter than many exploratory notebooks. Downstream research may add an explicit,
versioned imputation policy later, but it may not mutate the raw missingness artifact.
