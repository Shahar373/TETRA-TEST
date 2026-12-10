"""Render an AnalysisResult as text or JSON."""
from __future__ import annotations

import json
from typing import Any, Dict

from .engine import AnalysisResult


def to_json(res: AnalysisResult) -> str:
    return json.dumps(res.to_dict(), indent=2, sort_keys=True)


def to_text(res: AnalysisResult) -> str:
    L = []
    L.append("=== TETRA Track C passive security analysis ===")
    L.append(f"events: {res.event_count}  (observed={res.observed_count}, inferred={res.inferred_count})")
    if res.parse_errors or res.schema_errors:
        L.append(f"rejected records: parse={len(res.parse_errors)} schema={len(res.schema_errors)} "
                 f"(fail-closed: excluded from analysis)")
    L.append("")
    L.append("-- observed summary (facts only) --")
    for k, v in res.observed_summary.items():
        if k == "contexts":
            L.append(f"  contexts: {len(v)}")
        else:
            L.append(f"  {k}: {v}")
    L.append("")
    L.append("-- unavailable fields (reported, never guessed) --")
    L.append(f"  {res.unavailable_report}")
    L.append("")
    L.append("-- security-state transitions --")
    if not res.transitions:
        L.append("  (none)")
    for t in res.transitions:
        tag = " [DOWNGRADE]" if t.is_downgrade else ""
        L.append(f"  [{t.context}] {t.kind}: {t.from_value} -> {t.to_value}{tag} "
                 f"({t.from_event}->{t.to_event})")
    L.append("")
    L.append(f"-- findings ({len(res.findings)}) --")
    if not res.findings:
        L.append("  (none)")
    for f in res.findings:
        L.append(f"  [{f.severity.upper()}] {f.rule_id}: {f.title}")
        L.append(f"      kind={f.kind}  evidence={f.evidence_class}  confidence={f.confidence}")
        if f.cve_refs:
            L.append(f"      cve: {', '.join(f.cve_refs)}")
        if f.standard_refs:
            L.append(f"      refs: {', '.join(f.standard_refs)}")
        L.append(f"      events: {', '.join(f.event_ids)}")
        L.append(f"      {f.rationale}")
    L.append("")
    L.append("NOTE: findings are OBSERVATIONS or INFERENCES over offline fixtures. "
             "Inferences are capped at evidence class HYPOTHETICAL. Nothing here is a "
             "claim that a real network was (in)secure, nor that any key was recovered.")
    return "\n".join(L)
