"""Event model + JSONL loading with explicit unavailable handling."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

UNAVAILABLE = "unavailable"

# Algorithms whose confidentiality is SOURCE-DOCUMENTED as broken/weakened.
WEAK_AIE_ALGORITHMS = {"TEA1": "CVE-2022-24402"}
# Single-source (blog-only) weakening claims -> lower confidence.
SUSPECT_AIE_ALGORITHMS = {"TEA4": "[MB-AUTHFLAWS]", "TEA7": "[MB-AUTHFLAWS]"}
WEAK_E2EE_ALGORITHMS = {"E2EE_ID135_WEAK": "CVE-2025-52941"}


@dataclass
class SecurityEvent:
    """A normalized, read-only view of one security-event record.

    Missing fields are represented as UNAVAILABLE so downstream code can never
    silently treat "not observed" as a concrete value.
    """
    raw: Dict[str, Any]
    event_id: str
    security_event_type: str
    validation_status: str
    security_class: str = UNAVAILABLE
    encryption_state: str = UNAVAILABLE
    algorithm_id: str = UNAVAILABLE
    key_type: str = UNAVAILABLE
    authentication_state: str = UNAVAILABLE
    confidence: str = UNAVAILABLE
    timestamp: Optional[str] = None
    source: str = "synthetic_fixture"
    key_version_metadata: Dict[str, Any] = field(default_factory=dict)
    security_context: Dict[str, Any] = field(default_factory=dict)
    supported_aie_algorithms: List[str] = field(default_factory=list)
    evidence_reference: str = UNAVAILABLE
    fields_unavailable: List[str] = field(default_factory=list)

    @property
    def is_observed(self) -> bool:
        return self.validation_status == "observed"

    @property
    def is_inferred(self) -> bool:
        return self.validation_status == "inferred"

    @classmethod
    def from_record(cls, rec: Dict[str, Any]) -> "SecurityEvent":
        g = lambda k, d=UNAVAILABLE: rec.get(k, d)
        return cls(
            raw=rec,
            event_id=str(rec.get("event_id", "")),
            security_event_type=str(rec.get("security_event_type", UNAVAILABLE)),
            validation_status=str(rec.get("validation_status", UNAVAILABLE)),
            security_class=str(g("security_class")),
            encryption_state=str(g("encryption_state")),
            algorithm_id=str(g("algorithm_id")),
            key_type=str(g("key_type")),
            authentication_state=str(g("authentication_state")),
            confidence=str(g("confidence")),
            timestamp=rec.get("timestamp"),
            source=str(rec.get("source", "synthetic_fixture")),
            key_version_metadata=dict(rec.get("key_version_metadata") or {}),
            security_context=dict(rec.get("security_context") or {}),
            supported_aie_algorithms=list(rec.get("supported_aie_algorithms") or []),
            evidence_reference=str(g("evidence_reference")),
            fields_unavailable=list(rec.get("fields_unavailable") or []),
        )

    def context_key(self) -> str:
        """A stable key for the (network, LA, cell) this event belongs to."""
        c = self.security_context
        return f"{c.get('mni', '?')}/{c.get('la', '?')}/{c.get('cell', '?')}"


@dataclass
class LoadResult:
    events: List[SecurityEvent]
    parse_errors: List[Tuple[int, str]]      # (line_no, message)
    schema_errors: List[Tuple[int, str]]     # (line_no, message)


def load_jsonl(path: str, validate=None) -> LoadResult:
    """Load a JSONL fixture. Malformed lines are collected, not raised, so the
    engine can report them (fail-closed per-record, not per-file)."""
    from .schema import validate_record as default_validate
    validate = validate or default_validate
    events: List[SecurityEvent] = []
    parse_errors: List[Tuple[int, str]] = []
    schema_errors: List[Tuple[int, str]] = []
    with open(path, "r", encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError as e:
                parse_errors.append((n, f"JSON decode error: {e}"))
                continue
            errs = validate(rec)
            if errs:
                schema_errors.append((n, "; ".join(errs)))
                continue
            events.append(SecurityEvent.from_record(rec))
    return LoadResult(events, parse_errors, schema_errors)
