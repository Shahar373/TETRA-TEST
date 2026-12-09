#!/usr/bin/env python3
"""Regenerate the Track C reproducible research report.

Runs the offline analysis engine over every committed fixture and inventories
the machine-readable catalog, then writes a Markdown report. Output is
deterministic given the same commit (it records the git HEAD, not wall-clock
time), so the report reproduces exactly from a checkout.

Usage: python3 tools/security/research_report.py [--print]
Writes: docs/security/REPRODUCIBLE_REPORT.generated.md  (git-ignored)
"""
from __future__ import annotations

import glob
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

from tetra_sec.events import load_jsonl
from tetra_sec.engine import SecurityAnalysisEngine
from tetra_sec.schema import BACKEND

FIXTURES = os.path.join(ROOT, "testdata", "security", "fixtures")
CATALOG = os.path.join(ROOT, "docs", "security", "catalog", "vulnerabilities.json")
OUT = os.path.join(ROOT, "docs", "security", "REPRODUCIBLE_REPORT.generated.md")


def _git(*args) -> str:
    try:
        return subprocess.check_output(["git", "-C", ROOT, *args],
                                       stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return "unknown"


def _severity_counts(findings):
    out = {}
    for f in findings:
        out[f.severity] = out.get(f.severity, 0) + 1
    return out


def build() -> str:
    head = _git("rev-parse", "--short", "HEAD")
    branch = _git("rev-parse", "--abbrev-ref", "HEAD")
    engine = SecurityAnalysisEngine()
    L = []
    L.append("# Track C — Reproducible Research Report (generated)")
    L.append("")
    L.append(f"- branch: `{branch}`  commit: `{head}`")
    L.append(f"- schema-validation backend: `{BACKEND}`")
    L.append("- Regenerate with: `python3 tools/security/research_report.py`")
    L.append("")
    L.append("> Deterministic given the commit. Analysis is fully offline over "
             "synthetic fixtures. Nothing here is a claim about a real network.")
    L.append("")

    # Catalog inventory
    with open(CATALOG, encoding="utf-8") as fh:
        cat = json.load(fh)
    L.append("## Vulnerability catalog inventory")
    L.append(f"- catalog_version: `{cat['catalog_version']}`  last_verified: `{cat['last_verified']}`")
    L.append(f"- vulnerabilities: **{len(cat['vulnerabilities'])}**  "
             f"device_findings: **{len(cat['device_findings'])}**")
    nvd = sum(1 for v in cat["vulnerabilities"] if v.get("cve_authority_status") == "NVD-published")
    notnvd = sum(1 for v in cat["vulnerabilities"] if v.get("cve_authority_status") == "NOT-in-NVD-2026-12-09")
    nocve = sum(1 for v in cat["vulnerabilities"] if v.get("cve_authority_status") == "NO-CVE-ASSIGNED")
    L.append(f"- NVD-published: {nvd} · not-in-NVD (2026-12-09): {notnvd} · no-CVE: {nocve}")
    L.append("")

    # Engine results per fixture
    L.append("## Analysis-engine results per fixture")
    L.append("")
    L.append("| fixture | events | rejected | findings (by severity) | transitions (downgrades) |")
    L.append("|---------|-------:|---------:|------------------------|--------------------------|")
    for path in sorted(glob.glob(os.path.join(FIXTURES, "*.jsonl"))):
        name = os.path.basename(path)
        lr = load_jsonl(path)
        res = engine.analyze(lr.events, parse_errors=lr.parse_errors,
                             schema_errors=lr.schema_errors)
        sev = _severity_counts(res.findings)
        sev_s = ", ".join(f"{k}:{v}" for k, v in sorted(sev.items())) or "none"
        rej = len(lr.parse_errors) + len(lr.schema_errors)
        downg = sum(1 for t in res.transitions if t.is_downgrade)
        L.append(f"| `{name}` | {res.event_count} | {rej} | {sev_s} | "
                 f"{len(res.transitions)} ({downg}) |")
    L.append("")

    # Per-fixture finding rule ids (detail)
    L.append("## Findings detail (rule ids per fixture)")
    for path in sorted(glob.glob(os.path.join(FIXTURES, "*.jsonl"))):
        name = os.path.basename(path)
        lr = load_jsonl(path)
        res = engine.analyze(lr.events, parse_errors=lr.parse_errors,
                             schema_errors=lr.schema_errors)
        if res.findings:
            L.append(f"- `{name}`: " + ", ".join(
                f"{f.rule_id}({f.severity},{f.evidence_class})" for f in res.findings))
        else:
            L.append(f"- `{name}`: (no findings)")
    L.append("")
    L.append("## How to reproduce the test evidence")
    L.append("```sh")
    L.append("make -C src/security test            # C: AES KAT + property models (expect 13/13)")
    L.append("python3 -m pytest tests/security -q  # Python: engine/schema/props/fuzz (expect all pass)")
    L.append("python3 tools/security/fuzz_parser.py 4000 1337   # standalone fuzz (expect 0 failures)")
    L.append("```")
    L.append("")
    return "\n".join(L)


def main() -> int:
    report = build()
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(report)
    print(f"wrote {os.path.relpath(OUT, ROOT)}")
    if "--print" in sys.argv:
        print("\n" + report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
