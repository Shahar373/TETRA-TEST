"""Cross-cutting safety/honesty invariants the engine must always satisfy."""
import json

from conftest import fixture

from tetra_sec.events import load_jsonl, UNAVAILABLE
from tetra_sec.engine import SecurityAnalysisEngine, EVIDENCE_ORDER
from tetra_sec import report

ALL_FIXTURES = [
    "class3_healthy.jsonl", "multi_cipher_risky.jsonl",
    "e2ee_weak.jsonl", "unavailable_fields.jsonl", "malformed.jsonl",
]
SECRET_MARKERS = ["key_value", "key_bytes", "plaintext_key", "DEADBEEF", "secret_key"]


def _analyze(name):
    lr = load_jsonl(fixture(name))
    return SecurityAnalysisEngine().analyze(
        lr.events, parse_errors=lr.parse_errors, schema_errors=lr.schema_errors)


def test_no_secret_material_in_any_output():
    for name in ALL_FIXTURES:
        res = _analyze(name)
        blob = report.to_json(res) + "\n" + report.to_text(res)
        low = blob.lower()
        for marker in SECRET_MARKERS:
            assert marker.lower() not in low, f"{marker} leaked in {name}"


def test_inferences_capped_at_hypothetical():
    for name in ALL_FIXTURES:
        res = _analyze(name)
        for f in res.findings:
            if f.kind == "inference":
                assert f.evidence_class == "HYPOTHETICAL", \
                    f"{f.rule_id} inference not capped ({f.evidence_class})"


def test_all_findings_have_valid_evidence_class():
    for name in ALL_FIXTURES:
        res = _analyze(name)
        for f in res.findings:
            assert f.evidence_class in EVIDENCE_ORDER
            assert f.confidence in ("high", "medium", "low")
            assert f.severity in ("info", "low", "medium", "high", "critical")


def test_unavailable_fields_are_not_fabricated():
    """For records whose fields are unavailable/unknown, the engine must keep
    them unavailable/unknown, never substitute a concrete value."""
    res = _analyze("unavailable_fields.jsonl")
    # u1: algorithm_id/key_type/auth/security_class are unavailable
    assert res.unavailable_report["algorithm_id"] >= 1
    assert res.unavailable_report["authentication_state"] >= 1
    # engine must not have invented a concrete algorithm for these records
    algs = res.observed_summary["by_algorithm_id"]
    # only 'unavailable'/'unknown' should appear (no TEAx guessed)
    assert set(algs) <= {UNAVAILABLE, "unknown"}


def test_result_is_json_serializable():
    for name in ALL_FIXTURES:
        res = _analyze(name)
        json.loads(report.to_json(res))  # must round-trip


def test_rejected_records_excluded_from_counts():
    res = _analyze("malformed.jsonl")
    # 2 valid records loaded; 6 rejected and reported separately.
    assert res.event_count == 2
    assert len(res.parse_errors) + len(res.schema_errors) == 6
