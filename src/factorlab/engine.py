"""Leakage-resistant point-in-time factor engine."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from decimal import Decimal, localcontext

from factorlab.canonical import sha256
from factorlab.models import (
    MAX_OBSERVATIONS,
    Exclusion,
    FactorScore,
    Observation,
    Provenance,
    ResearchReport,
    ValidationError,
    normalized_id,
    utc,
)

REPORT_SCHEMA = "factorlab.report.v1"
MIN_ELIGIBLE = 3


def _input_identity(observation: Observation) -> tuple[str, datetime, datetime, int]:
    return (
        observation.security_id,
        observation.event_at,
        observation.available_at,
        observation.revision,
    )


def _canonical_observations(observations: tuple[Observation, ...]) -> tuple[Observation, ...]:
    """Return observations in stable identity order for order-independent lineage."""
    return tuple(sorted(observations, key=_input_identity))


def _selected_observations(
    observations: tuple[Observation, ...], as_of: datetime
) -> dict[str, Observation]:
    if len(observations) > MAX_OBSERVATIONS:
        raise ValidationError("observation budget exceeded")
    identities: set[tuple[str, datetime, datetime, int]] = set()
    normalized_seen: dict[str, str] = {}
    selected: dict[str, Observation] = {}
    for observation in observations:
        identity = _input_identity(observation)
        if identity in identities:
            raise ValidationError("duplicate observation identity")
        identities.add(identity)
        canonical_id = normalized_id(observation.security_id, field="security_id")
        prior_raw = normalized_seen.get(canonical_id)
        if prior_raw is not None and prior_raw != observation.security_id:
            raise ValidationError("normalized security identity collision")
        normalized_seen[canonical_id] = observation.security_id
        if observation.event_at > as_of or observation.available_at > as_of:
            continue
        current = selected.get(canonical_id)
        ordering = (observation.event_at, observation.available_at, observation.revision)
        if current is None or ordering > (
            current.event_at,
            current.available_at,
            current.revision,
        ):
            selected[canonical_id] = observation
        elif (
            current is not None
            and ordering
            == (
                current.event_at,
                current.available_at,
                current.revision,
            )
            and observation != current
        ):
            raise ValidationError("conflicting observation identity")
    return selected


def _report_payload(report: ResearchReport) -> dict[str, object]:
    return {
        "schema_version": report.schema_version,
        "as_of": report.as_of,
        "provenance_sha256": report.provenance_sha256,
        "observations_sha256": report.observations_sha256,
        "eligible_count": report.eligible_count,
        "exclusion_count": report.exclusion_count,
        "evidence_status": report.evidence_status,
        "scores": report.scores,
        "exclusions": report.exclusions,
    }


def build_report(
    provenance: Provenance,
    observations: tuple[Observation, ...],
    *,
    as_of: datetime,
) -> ResearchReport:
    """Build a deterministic snapshot without using information available later."""
    instant = utc(as_of, field="as_of")
    if provenance.retrieved_at < max((item.available_at for item in observations), default=instant):
        raise ValidationError("retrieved_at predates an observation's availability")
    selected = _selected_observations(observations, instant)
    raw_scores: list[tuple[str, Observation, Decimal]] = []
    exclusions: list[Exclusion] = []
    for security_id, observation in sorted(selected.items()):
        missing = [
            name
            for name, value in (
                ("close", observation.close),
                ("shares_outstanding", observation.shares_outstanding),
                ("book_equity", observation.book_equity),
            )
            if value is None
        ]
        if missing:
            exclusions.append(Exclusion(security_id, "missing:" + ",".join(missing)))
            continue
        close = observation.close
        shares_outstanding = observation.shares_outstanding
        book_equity = observation.book_equity
        if close is None or shares_outstanding is None or book_equity is None:
            raise RuntimeError("unreachable missing-value branch")
        with localcontext() as context:
            context.prec = 34
            score = book_equity / (close * shares_outstanding)
        raw_scores.append((security_id, observation, score))
    raw_scores.sort(key=lambda item: (-item[2], item[0]))
    scores = tuple(
        FactorScore(
            security_id=security_id,
            event_at=observation.event_at.isoformat().replace("+00:00", "Z"),
            available_at=observation.available_at.isoformat().replace("+00:00", "Z"),
            revision=observation.revision,
            book_to_market=format(score.quantize(Decimal("0.00000001")), "f"),
            rank=rank,
        )
        for rank, (security_id, observation, score) in enumerate(raw_scores, start=1)
    )
    report = ResearchReport(
        schema_version=REPORT_SCHEMA,
        as_of=instant.isoformat().replace("+00:00", "Z"),
        provenance_sha256=sha256(provenance),
        observations_sha256=sha256(_canonical_observations(observations)),
        eligible_count=len(scores),
        exclusion_count=len(exclusions),
        evidence_status="sufficient" if len(scores) >= MIN_ELIGIBLE else "insufficient_evidence",
        scores=scores,
        exclusions=tuple(exclusions),
        report_sha256="",
    )
    return replace(report, report_sha256=sha256(_report_payload(report)))


def verify_report(
    report: ResearchReport,
    provenance: Provenance,
    observations: tuple[Observation, ...],
) -> bool:
    """Independently replay a report and compare every public field."""
    rebuilt = build_report(
        provenance,
        observations,
        as_of=datetime.fromisoformat(report.as_of.replace("Z", "+00:00")),
    )
    return rebuilt == report
