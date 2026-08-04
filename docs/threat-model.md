# Threat model

## Protected properties

- No record unavailable at `as_of` influences a snapshot.
- Duplicate or conflicting identities fail closed.
- Missing observations cannot silently improve the eligible universe.
- Canonical reports expose input and provenance lineage.
- Resource budgets bound input bytes, rows, identifiers, sources, and decimal precision.
- Future-announced membership and terminal records cannot enter an earlier evaluation.
- Missing and delisted constituents cannot disappear from the portfolio denominator.

## Untrusted inputs

Dataset JSON, identifiers, timestamps, decimal strings, schema versions, provenance claims, and report files
are untrusted. The parser rejects duplicate JSON keys and unknown top-level fields.

## Out of scope

SHA-256 is not a signature. v0.1 does not authenticate licenses or sources, sandbox code, fetch networks,
encrypt data, prevent a malicious operator from supplying a biased universe, or establish economic validity.
The split convention is explicit but does not replace a full corporate-action master or identifier history.
