# Architecture

FactorLab treats time and lineage as domain data, not metadata added after a result exists.

1. The strict I/O boundary validates a bounded, licensed, versioned dataset.
2. Immutable observations retain both `event_at` and `available_at`.
3. The engine selects the latest record whose event and availability are no later than `as_of`.
4. Exact `Decimal` arithmetic computes book-to-market; missing inputs become exclusions.
5. Canonical serialization binds the report to provenance and all supplied observations.
6. Independent replay reconstructs the report instead of trusting its checksum field.

The report hashes all supplied records, including future-ineligible records, so removal of an inconvenient
late revision changes lineage even when the as-of scores remain identical.

The v0.2 return boundary is separate from factor scoring. Membership intervals determine the formation
universe, while terminal records carry split, dividend, price, availability, and delisting states. A policy
hash records equal weighting and fail-closed missingness. No partial portfolio return is emitted.
