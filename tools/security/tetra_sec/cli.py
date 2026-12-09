"""CLI: analyze an offline JSONL fixture of security events.

Usage:
    python3 -m tetra_sec.cli analyze <fixture.jsonl> [--json]
    python3 -m tetra_sec.cli validate <fixture.jsonl>

Runs fully offline. No RF, no network.
"""
from __future__ import annotations

import argparse
import sys

from .events import load_jsonl
from .engine import SecurityAnalysisEngine
from . import report
from .schema import BACKEND


def _cmd_analyze(args) -> int:
    lr = load_jsonl(args.fixture)
    res = SecurityAnalysisEngine().analyze(
        lr.events, parse_errors=lr.parse_errors, schema_errors=lr.schema_errors)
    print(report.to_json(res) if args.json else report.to_text(res))
    return 0


def _cmd_validate(args) -> int:
    lr = load_jsonl(args.fixture)
    bad = lr.parse_errors + lr.schema_errors
    print(f"schema backend: {BACKEND}")
    print(f"valid records: {len(lr.events)}; rejected: {len(bad)}")
    for n, msg in bad:
        print(f"  line {n}: {msg}")
    return 0 if not bad else 2


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="tetra_sec", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("analyze", help="analyze a JSONL fixture")
    a.add_argument("fixture")
    a.add_argument("--json", action="store_true", help="emit JSON instead of text")
    a.set_defaults(func=_cmd_analyze)
    v = sub.add_parser("validate", help="schema-validate a JSONL fixture")
    v.add_argument("fixture")
    v.set_defaults(func=_cmd_validate)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
