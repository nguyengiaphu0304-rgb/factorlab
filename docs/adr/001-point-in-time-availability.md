# ADR-001: Separate event time from availability time

Status: accepted

## Decision

Every observation stores both `event_at` and `available_at`; snapshot eligibility requires both to be no later
than the decision instant. The newest eligible revision wins deterministically.

## Consequences

This prevents a common look-ahead path where a restated historical fundamental is joined by fiscal period but
was not public at the modeled decision. It requires data vendors or ingestion adapters to preserve release
timestamps and makes missing availability a hard error rather than an optimistic assumption.

