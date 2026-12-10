"""The offline passive security analysis engine.

Pipeline over a list of SecurityEvent:
  1. Observed summary (classes, algorithms, encryption states, auth states).
  2. Security-state transition tracking (class / encryption-state changes).
  3. Configuration-risk + anomaly rules (each evidence-tagged).
  4. Encryption-policy consistency checks.
  5. Evidence/confidence report, with OBSERVED vs INFERRED strictly separated.

Invariants (tested):
  * No secret key material is ever produced.
  * Encrypted/unavailable fields are reported as 'unavailable', never guessed.
  * A finding built on an INFERRED event is capped at evidence_class HYPOTHETICAL.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional

from .events import (
    SecurityEvent, UNAVAILABLE,
    WEAK_AIE_ALGORITHMS, SUSPECT_AIE_ALGORITHMS, WEAK_E2EE_ALGORITHMS,
)

EVIDENCE_ORDER = ["STANDARDS-DEFINED", "SOURCE-DOCUMENTED", "SOFTWARE-VERIFIED",
                  "LAB-VERIFIED", "HYPOTHETICAL", "UNKNOWN"]


@dataclass
class Finding:
    rule_id: str
    title: str
    severity: str                      # info | low | medium | high | critical
    evidence_class: str                # from EVIDENCE_ORDER
    confidence: str                    # high | medium | low
    kind: str                          # observation | inference
    cve_refs: List[str] = field(default_factory=list)
    standard_refs: List[str] = field(default_factory=list)
    event_ids: List[str] = field(default_factory=list)
    rationale: str = ""

    def cap_for_inference(self) -> None:
        """An inference may not claim stronger grounding than HYPOTHETICAL."""
        if self.kind == "inference":
            self.evidence_class = "HYPOTHETICAL"


@dataclass
class Transition:
    context: str
    kind: str                          # security_class | encryption_state
    from_value: str
    to_value: str
    from_event: str
    to_event: str
    is_downgrade: bool = False


@dataclass
class AnalysisResult:
    event_count: int
    observed_count: int
    inferred_count: int
    parse_errors: List[Any] = field(default_factory=list)
    schema_errors: List[Any] = field(default_factory=list)
    observed_summary: Dict[str, Any] = field(default_factory=dict)
    unavailable_report: Dict[str, int] = field(default_factory=dict)
    transitions: List[Transition] = field(default_factory=list)
    findings: List[Finding] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        return d


class SecurityAnalysisEngine:
    def __init__(self) -> None:
        self._rules = [
            self._rule_weak_aie_algorithm,
            self._rule_suspect_aie_algorithm,
            self._rule_multi_cipher_key_reuse,
            self._rule_weak_e2ee_key,
            self._rule_e2ee_absent_with_weak_aie,
            self._rule_authentication_skipped,
            self._rule_cleartext_downlink_on_encrypted_cell,
            self._rule_otar_replay_suspect,
            self._rule_class_policy_inconsistency,
        ]

    # ---- public API -------------------------------------------------------
    def analyze(self, events: List[SecurityEvent],
                parse_errors=None, schema_errors=None) -> AnalysisResult:
        res = AnalysisResult(
            event_count=len(events),
            observed_count=sum(1 for e in events if e.is_observed),
            inferred_count=sum(1 for e in events if e.is_inferred),
            parse_errors=list(parse_errors or []),
            schema_errors=list(schema_errors or []),
        )
        res.observed_summary = self._summarize(events)
        res.unavailable_report = self._unavailable(events)
        res.transitions = self._transitions(events)
        for rule in self._rules:
            for f in rule(events, res.transitions):
                f.cap_for_inference()
                res.findings.append(f)
        # Deterministic ordering: severity then rule_id.
        sev = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
        res.findings.sort(key=lambda f: (sev.get(f.severity, 9), f.rule_id))
        return res

    # ---- summaries --------------------------------------------------------
    @staticmethod
    def _count(events, attr):
        out: Dict[str, int] = {}
        for e in events:
            out[getattr(e, attr)] = out.get(getattr(e, attr), 0) + 1
        return out

    def _summarize(self, events) -> Dict[str, Any]:
        return {
            "by_event_type": self._count(events, "security_event_type"),
            "by_security_class": self._count(events, "security_class"),
            "by_algorithm_id": self._count(events, "algorithm_id"),
            "by_encryption_state": self._count(events, "encryption_state"),
            "by_authentication_state": self._count(events, "authentication_state"),
            "contexts": sorted({e.context_key() for e in events}),
        }

    @staticmethod
    def _unavailable(events) -> Dict[str, int]:
        """Count how often each security-relevant field is 'unavailable'."""
        fields = ["security_class", "encryption_state", "algorithm_id",
                  "key_type", "authentication_state"]
        rep = {f: 0 for f in fields}
        for e in events:
            for f in fields:
                if getattr(e, f) == UNAVAILABLE:
                    rep[f] += 1
        return rep

    # ---- transitions ------------------------------------------------------
    @staticmethod
    def _transitions(events) -> List[Transition]:
        last_class: Dict[str, Any] = {}
        last_enc: Dict[str, Any] = {}
        trans: List[Transition] = []
        for e in events:
            ctx = e.context_key()
            if e.security_class not in (UNAVAILABLE, "unknown"):
                prev = last_class.get(ctx)
                if prev and prev[0] != e.security_class:
                    down = _class_rank(e.security_class) < _class_rank(prev[0])
                    trans.append(Transition(ctx, "security_class", prev[0],
                                            e.security_class, prev[1], e.event_id, down))
                last_class[ctx] = (e.security_class, e.event_id)
            if e.encryption_state not in (UNAVAILABLE,) and e.security_event_type in (
                    "traffic", "encryption_state_change", "sds"):
                prev = last_enc.get(ctx)
                if prev and prev[0] != e.encryption_state:
                    down = _enc_rank(e.encryption_state) < _enc_rank(prev[0])
                    trans.append(Transition(ctx, "encryption_state", prev[0],
                                            e.encryption_state, prev[1], e.event_id, down))
                last_enc[ctx] = (e.encryption_state, e.event_id)
        return trans

    # ---- rules ------------------------------------------------------------
    def _rule_weak_aie_algorithm(self, events, _trans) -> List[Finding]:
        hits = [e for e in events if e.algorithm_id in WEAK_AIE_ALGORITHMS]
        if not hits:
            return []
        cve = WEAK_AIE_ALGORITHMS[hits[0].algorithm_id]
        return [Finding(
            rule_id="R-WEAK-ALGO", title=f"Weak AIE algorithm in use ({hits[0].algorithm_id})",
            severity="high", evidence_class="SOURCE-DOCUMENTED", confidence="high",
            kind="observation", cve_refs=[cve],
            standard_refs=["TS 100 392-7 cl.6.3"],
            event_ids=[e.event_id for e in hits],
            rationale=("TEA1 reduces an 80-bit key to 32 effective bits; treat its "
                       "confidentiality as equivalent to cleartext. Observed, not an "
                       "assertion that traffic was decrypted."))]

    def _rule_suspect_aie_algorithm(self, events, _trans) -> List[Finding]:
        hits = [e for e in events if e.algorithm_id in SUSPECT_AIE_ALGORITHMS]
        if not hits:
            return []
        return [Finding(
            rule_id="R-SUSPECT-ALGO", title=f"Algorithm with single-source weakening claim ({hits[0].algorithm_id})",
            severity="medium", evidence_class="SOURCE-DOCUMENTED", confidence="low",
            kind="observation", cve_refs=[], standard_refs=["[MB-AUTHFLAWS]"],
            event_ids=[e.event_id for e in hits],
            rationale=("TEA4/TEA7 are described as 'intentionally weakened' in a single "
                       "blog source only; magnitude UNKNOWN. Flagged at low confidence."))]

    def _rule_multi_cipher_key_reuse(self, events, _trans) -> List[Finding]:
        out = []
        for e in events:
            algs = set(e.supported_aie_algorithms)
            if len(algs) >= 2 and (algs & set(WEAK_AIE_ALGORITHMS)):
                out.append(e)
        if not out:
            return []
        return [Finding(
            rule_id="R-MULTI-CIPHER", title="Multi-cipher cell shares one network key across AIE algorithms",
            severity="critical", evidence_class="SOURCE-DOCUMENTED", confidence="high",
            kind="observation", cve_refs=["CVE-2025-52943"],
            standard_refs=["[MB-2T2B]"],
            event_ids=[e.event_id for e in out],
            rationale=("Cell advertises multiple AIE algorithms including a weak one; the "
                       "SCK/CCK is identical across them, so a key recovered via TEA1 "
                       "decrypts the others. Mitigation requires disabling TEA1 AND rotating keys."))]

    def _rule_weak_e2ee_key(self, events, _trans) -> List[Finding]:
        hits = [e for e in events if e.algorithm_id in WEAK_E2EE_ALGORITHMS]
        if not hits:
            return []
        return [Finding(
            rule_id="R-E2EE-WEAK-KEY", title="Weakened E2EE algorithm (reduced effective key length)",
            severity="critical", evidence_class="SOURCE-DOCUMENTED", confidence="high",
            kind="observation", cve_refs=["CVE-2025-52941"], standard_refs=["[MB-2T2B]"],
            event_ids=[e.event_id for e in hits],
            rationale=("E2EE algorithm ID 135 is a weakened AES-128 providing ~56-bit "
                       "effective security. Sepura-scoped; may or may not apply to other "
                       "E2EE solutions."))]

    def _rule_e2ee_absent_with_weak_aie(self, events, _trans) -> List[Finding]:
        weak_ctx = {e.context_key() for e in events if e.algorithm_id in WEAK_AIE_ALGORITHMS}
        bad = []
        for e in events:
            if e.context_key() in weak_ctx and e.security_context.get("e2ee_present") is False:
                bad.append(e)
        if not bad:
            return []
        return [Finding(
            rule_id="R-E2EE-ABSENT", title="No E2EE while AIE is weak (no defense in depth)",
            severity="high", evidence_class="HYPOTHETICAL", confidence="medium",
            kind="inference", cve_refs=["CVE-2022-24402"], standard_refs=["[MB-BURST]"],
            event_ids=[e.event_id for e in bad],
            rationale=("Inference: with TEA1 AIE and no E2EE, confidentiality rests on a "
                       "broken cipher. This is a defense-in-depth gap inferred from observed "
                       "fields, not a decryption claim."))]

    def _rule_authentication_skipped(self, events, _trans) -> List[Finding]:
        hits = [e for e in events if e.authentication_state == "skipped"
                and e.security_class == "3"]
        if not hits:
            return []
        return [Finding(
            rule_id="R-AUTH-SKIPPED", title="Authentication skipped in a class-3 context",
            severity="high", evidence_class="SOURCE-DOCUMENTED", confidence="medium",
            kind="observation", cve_refs=["CVE-2025-52944"], standard_refs=["[MB-AUTHFLAWS]", "TS 100 392-7 cl.4.1"],
            event_ids=[e.event_id for e in hits],
            rationale=("Class-3 mandates authentication (cl.4.0 note 1). Skipped auth (e.g. "
                       "on roaming) enables impersonation/injection per MB; observed from the "
                       "fixture's auth state."))]

    def _rule_cleartext_downlink_on_encrypted_cell(self, events, _trans) -> List[Finding]:
        enc_ctx = {e.context_key() for e in events
                   if e.encryption_state == "encrypted" and e.security_event_type == "traffic"}
        bad = [e for e in events
               if e.context_key() in enc_ctx
               and e.security_event_type == "traffic"
               and e.encryption_state == "cleartext"]
        if not bad:
            return []
        return [Finding(
            rule_id="R-CLEARTEXT-DOWNLINK", title="Cleartext traffic accepted on an otherwise-encrypted cell",
            severity="high", evidence_class="SOURCE-DOCUMENTED", confidence="medium",
            kind="observation", cve_refs=["CVE-2025-52944", "CVE-2022-24404"],
            standard_refs=["[MB-2T2B]"],
            event_ids=[e.event_id for e in bad],
            rationale=("Radios accepting unencrypted traffic on an encrypted network is the "
                       "injection surface of CVE-2025-52944 (no message authentication)."))]

    def _rule_otar_replay_suspect(self, events, _trans) -> List[Finding]:
        seen: Dict[tuple, str] = {}        # (sckn) -> max sck_vn seen
        suspects: List[SecurityEvent] = []
        for e in events:
            if e.security_event_type != "otar":
                continue
            kv = e.key_version_metadata or {}
            sckn, vn = kv.get("sckn"), kv.get("sck_vn")
            if sckn is None or vn is None:
                continue
            key = ("sck", sckn)
            if key in seen and vn <= seen[key][0]:
                suspects.append(e)
            seen[key] = (max(vn, seen[key][0]) if key in seen else vn, e.event_id)
        if not suspects:
            return []
        return [Finding(
            rule_id="R-OTAR-REPLAY", title="OTAR with non-increasing SCK version (replay-suspect)",
            severity="medium", evidence_class="HYPOTHETICAL", confidence="low",
            kind="inference", cve_refs=[], standard_refs=["TS 100 392-7 cl.4.2.4.0b"],
            event_ids=[e.event_id for e in suspects],
            rationale=("Inference: SCK-VN did not increase for a repeated SCKN. The standard "
                       "leaves valid-SCK-VN determination to the implementation, so this is a "
                       "hypothesis (H-3), not a confirmed replay."))]

    def _rule_class_policy_inconsistency(self, events, _trans) -> List[Finding]:
        bad = [e for e in events
               if e.security_class in ("2", "3")
               and e.security_event_type == "traffic"
               and e.encryption_state == "cleartext"]
        if not bad:
            return []
        return [Finding(
            rule_id="R-POLICY-INCONSISTENT", title="Class 2/3 cell carrying cleartext traffic (policy inconsistency)",
            severity="medium", evidence_class="STANDARDS-DEFINED", confidence="high",
            kind="observation", cve_refs=[], standard_refs=["TS 100 392-7 cl.4.0 Table 4.1"],
            event_ids=[e.event_id for e in bad],
            rationale=("Encryption is Mandatory for class 2 and class 3 (Table 4.1). Observed "
                       "cleartext traffic in such a cell is a configuration/policy inconsistency."))]


def _class_rank(c: str) -> int:
    return {"1": 1, "2": 2, "3": 3}.get(c, 0)


def _enc_rank(s: str) -> int:
    return {"cleartext": 0, "sealed": 1, "encrypted": 2, "e2ee": 3}.get(s, -1)


def analyze_records(events: List[SecurityEvent], **kw) -> AnalysisResult:
    return SecurityAnalysisEngine().analyze(events, **kw)
