"""Seeded property-based tests (stdlib random; no external deps).

Two families:
  A. Cryptographic weakness-CLASS properties, re-expressed in Python (the C
     harness proves the same on its toy models; here we property-test the maths
     over random inputs).
  B. Engine robustness properties over random event streams.
"""
import os
import random
import sys

from conftest import FIXTURES  # noqa: F401  (ensures sys.path set up)

from tetra_sec.events import SecurityEvent
from tetra_sec.engine import SecurityAnalysisEngine, EVIDENCE_ORDER
from tetra_sec import report


# ---------- A. cryptographic property classes -------------------------------

def _xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))


def test_keystream_reuse_leaks_xor_property():
    rnd = random.Random(1)
    for _ in range(3000):
        n = rnd.randint(1, 32)
        p1 = bytes(rnd.randrange(256) for _ in range(n))
        p2 = bytes(rnd.randrange(256) for _ in range(n))
        ks = bytes(rnd.randrange(256) for _ in range(n))
        c1, c2 = _xor(p1, ks), _xor(p2, ks)
        # Reused keystream cancels: c1 ^ c2 == p1 ^ p2  (CVE-2022-24401 class)
        assert _xor(c1, c2) == _xor(p1, p2)
        # Known p1 fully recovers p2
        assert _xor(c2, _xor(c1, p1)) == p2


def test_malleability_without_mac_property():
    rnd = random.Random(2)
    for _ in range(3000):
        n = rnd.randint(1, 32)
        p = bytes(rnd.randrange(256) for _ in range(n))
        ks = bytes(rnd.randrange(256) for _ in range(n))
        delta = bytes(rnd.randrange(256) for _ in range(n))
        c = _xor(p, ks)
        forged = _xor(_xor(c, delta), ks)   # attacker has no key
        # Flipping ciphertext by delta flips plaintext by delta (CVE-2022-24404 class)
        assert forged == _xor(p, delta)


def test_effective_strength_property():
    """A function depending only on `eff` bits is recoverable in <= 2^eff tries,
    independent of nominal width (CVE-2022-24402 / CVE-2025-52941 class)."""
    rnd = random.Random(3)

    def prf(key, eff):
        return (key & ((1 << eff) - 1)) * 2654435761 & 0xFFFFFFFF

    for _ in range(200):
        eff = rnd.randint(1, 12)
        nominal = rnd.randint(eff, 48)
        secret = rnd.randrange(1 << nominal)
        target = prf(secret, eff)
        tries = 0
        found = None
        for k in range(1 << eff):
            tries += 1
            if prf(k, eff) == target:
                found = k
                break
        assert found is not None
        assert tries <= (1 << eff)
        assert (found & ((1 << eff) - 1)) == (secret & ((1 << eff) - 1))


# ---------- B. engine robustness properties ---------------------------------

_EVT_TYPES = ["traffic", "otar", "authentication", "class_change", "sds",
              "cell_sysinfo", "anomaly"]
_CLASSES = ["1", "2", "3", "unknown", "unavailable"]
_ALGS = ["TEA1", "TEA2", "TEA3", "TEA7", "E2EE_ID135_WEAK", "unknown", "unavailable"]
_ENC = ["cleartext", "encrypted", "sealed", "e2ee", "unavailable"]
_VS = ["observed", "inferred", "unavailable"]


def _random_event(rnd, i):
    rec = {
        "schema_version": "1.0.0",
        "event_id": f"p{i}",
        "security_event_type": rnd.choice(_EVT_TYPES),
        "validation_status": rnd.choice(_VS),
        "security_class": rnd.choice(_CLASSES),
        "algorithm_id": rnd.choice(_ALGS),
        "encryption_state": rnd.choice(_ENC),
        "authentication_state": rnd.choice(["none", "success", "failure", "skipped", "unavailable"]),
        "supported_aie_algorithms": rnd.sample(["TEA1", "TEA2", "TEA3", "TEA7"], rnd.randint(0, 3)),
        "security_context": {"mni": "LAB-P", "la": str(rnd.randint(1, 3)),
                             "cell": rnd.choice(["A", "B"]),
                             "e2ee_present": rnd.choice([True, False, None])},
        "key_version_metadata": {"sckn": rnd.randint(0, 32), "sck_vn": rnd.randint(0, 9)},
    }
    return SecurityEvent.from_record(rec)


def test_engine_never_leaks_and_caps_inferences_over_random_streams():
    rnd = random.Random(99)
    engine = SecurityAnalysisEngine()
    for _ in range(400):
        events = [_random_event(rnd, i) for i in range(rnd.randint(0, 25))]
        res = engine.analyze(events)
        blob = (report.to_json(res) + report.to_text(res)).lower()
        for marker in ("key_value", "key_bytes", "plaintext_key", "secret_key"):
            assert marker not in blob
        for f in res.findings:
            assert f.evidence_class in EVIDENCE_ORDER
            if f.kind == "inference":
                assert f.evidence_class == "HYPOTHETICAL"
        # counts are consistent
        assert res.event_count == len(events)
        assert res.observed_count + res.inferred_count <= len(events)
