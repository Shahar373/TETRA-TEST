"""Engine findings over the synthetic fixtures."""
from conftest import fixture

from tetra_sec.events import load_jsonl
from tetra_sec.engine import SecurityAnalysisEngine


def _analyze(name):
    lr = load_jsonl(fixture(name))
    return SecurityAnalysisEngine().analyze(
        lr.events, parse_errors=lr.parse_errors, schema_errors=lr.schema_errors)


def _rule_ids(res):
    return {f.rule_id for f in res.findings}


def test_healthy_has_no_high_or_critical():
    res = _analyze("class3_healthy.jsonl")
    assert all(f.severity not in ("high", "critical") for f in res.findings)
    # healthy fixture is clean -> no findings at all
    assert res.findings == []


def test_risky_triggers_expected_rules():
    res = _analyze("multi_cipher_risky.jsonl")
    rid = _rule_ids(res)
    for expected in {"R-WEAK-ALGO", "R-MULTI-CIPHER", "R-AUTH-SKIPPED",
                     "R-CLEARTEXT-DOWNLINK", "R-OTAR-REPLAY", "R-POLICY-INCONSISTENT"}:
        assert expected in rid, f"missing {expected}: got {rid}"


def test_multi_cipher_is_critical_with_cve():
    res = _analyze("multi_cipher_risky.jsonl")
    f = next(f for f in res.findings if f.rule_id == "R-MULTI-CIPHER")
    assert f.severity == "critical"
    assert "CVE-2025-52943" in f.cve_refs
    assert f.evidence_class == "SOURCE-DOCUMENTED"


def test_weak_algo_cites_cve_24402():
    res = _analyze("multi_cipher_risky.jsonl")
    f = next(f for f in res.findings if f.rule_id == "R-WEAK-ALGO")
    assert "CVE-2022-24402" in f.cve_refs


def test_transitions_flag_downgrades():
    res = _analyze("multi_cipher_risky.jsonl")
    downgrades = [t for t in res.transitions if t.is_downgrade]
    kinds = {t.kind for t in downgrades}
    assert "security_class" in kinds   # 3 -> 2
    assert "encryption_state" in kinds  # encrypted -> cleartext


def test_e2ee_weak_key_detected():
    res = _analyze("e2ee_weak.jsonl")
    f = next(f for f in res.findings if f.rule_id == "R-E2EE-WEAK-KEY")
    assert f.severity == "critical"
    assert "CVE-2025-52941" in f.cve_refs


def test_findings_sorted_by_severity():
    res = _analyze("multi_cipher_risky.jsonl")
    order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
    sev = [order[f.severity] for f in res.findings]
    assert sev == sorted(sev)
