#!/usr/bin/env python3
"""Offline differential/robustness fuzzer for the security-event parser.

Feeds random bytes, malformed JSON, and mutated-but-plausible records to the
fail-closed loader + engine and asserts the SAFETY invariants always hold:

  * never crash (every input either parses+validates or is rejected cleanly);
  * never emit secret-shaped material;
  * inferences never exceed evidence class HYPOTHETICAL.

Fuzzes OUR OWN offline parser only. No RF, no network. Deterministic with a
fixed seed so runs are reproducible.

Usage: python3 tools/security/fuzz_parser.py [iterations] [seed]
"""
from __future__ import annotations

import json
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tetra_sec.events import load_jsonl
from tetra_sec.engine import SecurityAnalysisEngine
from tetra_sec import report

_SECRET_MARKERS = ("key_value", "key_bytes", "plaintext_key", "secret_key")
_ENUM_POOL = {
    "security_event_type": ["traffic", "otar", "authentication", "class_change",
                            "anomaly", "sds", "bogus", ""],
    "security_class": ["1", "2", "3", "unknown", "unavailable", "9", 3, None],
    "encryption_state": ["cleartext", "encrypted", "sealed", "e2ee", "unavailable", "maybe"],
    "algorithm_id": ["TEA1", "TEA3", "E2EE_ID135_WEAK", "unknown", "nope"],
    "validation_status": ["observed", "inferred", "unavailable", "???"],
}


def _random_line(rnd: random.Random) -> str:
    choice = rnd.random()
    if choice < 0.25:
        # pure garbage bytes (newlines stripped so one logical line == one
        # physical line; embedded newlines are a fixture artefact, not a target)
        n = rnd.randint(0, 40)
        s = "".join(chr(rnd.randint(1, 255)) for _ in range(n))
        return s.replace("\n", " ").replace("\r", " ")
    if choice < 0.45:
        # truncated / broken JSON
        return '{"schema_version":"1.0.0","event_id":"' + "x" * rnd.randint(0, 5)
    # a mutated record (sometimes valid, sometimes not)
    rec = {
        "schema_version": rnd.choice(["1.0.0", "1.0.0", "0.1", 1]),
        "event_id": f"f{rnd.randint(0, 9999)}",
        "security_event_type": rnd.choice(_ENUM_POOL["security_event_type"]),
        "validation_status": rnd.choice(_ENUM_POOL["validation_status"]),
    }
    if rnd.random() < 0.7:
        rec["security_class"] = rnd.choice(_ENUM_POOL["security_class"])
    if rnd.random() < 0.7:
        rec["encryption_state"] = rnd.choice(_ENUM_POOL["encryption_state"])
    if rnd.random() < 0.6:
        rec["algorithm_id"] = rnd.choice(_ENUM_POOL["algorithm_id"])
    if rnd.random() < 0.5:
        rec["supported_aie_algorithms"] = rnd.sample(
            ["TEA1", "TEA2", "TEA3", "TEA7"], rnd.randint(0, 3))
    if rnd.random() < 0.15:
        # try to sneak in forbidden key material -> must be rejected+redacted
        rec[rnd.choice(["key_value", "key_bytes", "secret"])] = "AABBCCDD"
    if rnd.random() < 0.2:
        rec["key_version_metadata"] = {"sckn": rnd.randint(0, 40),
                                       "sck_vn": rnd.randint(0, 9)}
    try:
        return json.dumps(rec)
    except (TypeError, ValueError):
        return "{broken"


def run(iterations: int = 2000, seed: int = 1337) -> int:
    rnd = random.Random(seed)
    engine = SecurityAnalysisEngine()
    failures = 0
    for i in range(iterations):
        lines = [_random_line(rnd) for _ in range(rnd.randint(1, 8))]
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as tf:
            tf.write("\n".join(lines))
            path = tf.name
        try:
            lr = load_jsonl(path)
            res = engine.analyze(lr.events, parse_errors=lr.parse_errors,
                                 schema_errors=lr.schema_errors)
            blob = (report.to_json(res) + report.to_text(res)).lower()
            for m in _SECRET_MARKERS:
                if m in blob:
                    print(f"[FAIL] iter {i}: secret marker '{m}' leaked")
                    failures += 1
                    break
            for f in res.findings:
                if f.kind == "inference" and f.evidence_class != "HYPOTHETICAL":
                    print(f"[FAIL] iter {i}: inference {f.rule_id} not capped")
                    failures += 1
            # every input line is either an accepted event or a reported error
            # Mirror load_jsonl's skip rule exactly: strip, then skip empty / '#'.
            total_lines = len([ln for ln in lines
                               if ln.strip() and not ln.strip().startswith("#")])
            accounted = len(lr.events) + len(lr.parse_errors) + len(lr.schema_errors)
            if accounted != total_lines:
                print(f"[FAIL] iter {i}: {total_lines} lines but {accounted} accounted")
                failures += 1
        except Exception as e:  # a crash is a fuzz failure
            print(f"[FAIL] iter {i}: parser crashed: {e!r}")
            failures += 1
        finally:
            os.unlink(path)
    print(f"fuzz: {iterations} iterations, {failures} failures (seed={seed})")
    return 1 if failures else 0


if __name__ == "__main__":
    it = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    sd = int(sys.argv[2]) if len(sys.argv) > 2 else 1337
    sys.exit(run(it, sd))
