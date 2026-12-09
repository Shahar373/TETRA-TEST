# Track C — Engineering Handoff

Branch: `research/track-c-security`. Independent TETRA security research
platform: standards cross-reference, vulnerability knowledge base, cryptographic
*property* validation harness, and an offline passive security analysis engine.
All claims carry an evidence class
([`evidence/EVIDENCE_CLASSIFICATION.md`](evidence/EVIDENCE_CLASSIFICATION.md)).

> **One-line honesty statement:** nothing in this repository is `LAB-VERIFIED`;
> there is no exploitation/interception/key-recovery tooling; no proprietary TEA
> or TAA1 primitive is implemented; a passing test proves a property of this
> code, never that a real network is (in)secure.

---

## 1. Build & test matrix (reproducible)

| What | Command | Result (this snapshot) |
|------|---------|------------------------|
| C crypto validation | `make -C src/security test` | **13/13 pass** (AES KAT vs FIPS-197 + property models + KSG refusal) |
| Python engine/schema/props/fuzz | `python3 -m pytest tests/security -q` | **32 passed** |
| Standalone fuzz | `python3 tools/security/fuzz_parser.py 4000 1337` | **0 failures** (also seed 2026/424242) |
| CLI (analyze) | `PYTHONPATH=tools/security python3 -m tetra_sec.cli analyze testdata/security/fixtures/multi_cipher_risky.jsonl` | 7 findings, 2 downgrades |
| Reproducible report | `python3 tools/security/research_report.py` | writes `docs/security/REPRODUCIBLE_REPORT.generated.md` (git-ignored) |

Toolchain used: gcc 13 (C99), Python 3.13, `jsonschema` 4.26 (engine falls back
to a built-in minimal validator if absent), `pytest` 9.

## 2. Deliverables checklist (vs the brief)

| Mandatory deliverable | Status | Path |
|-----------------------|--------|------|
| SECURITY_ARCHITECTURE.md | ✅ | `docs/security/SECURITY_ARCHITECTURE.md` |
| ETSI_SECURITY_CROSS_REFERENCE.md | ✅ | `docs/security/ETSI_SECURITY_CROSS_REFERENCE.md` |
| CRYPTOGRAPHIC_ALGORITHMS.md | ✅ | `docs/security/CRYPTOGRAPHIC_ALGORITHMS.md` |
| KEY_LIFECYCLE.md | ✅ | `docs/security/KEY_LIFECYCLE.md` |
| OTAR_RESEARCH.md | ✅ | `docs/security/OTAR_RESEARCH.md` |
| PASSIVE_OBSERVABILITY_MATRIX.md | ✅ | `docs/security/PASSIVE_OBSERVABILITY_MATRIX.md` |
| MIDNIGHT_BLUE_2023.md | ✅ | `docs/security/MIDNIGHT_BLUE_2023.md` |
| MIDNIGHT_BLUE_2025.md | ✅ | `docs/security/MIDNIGHT_BLUE_2025.md` |
| VULNERABILITY_MATRIX.csv | ✅ | `docs/security/VULNERABILITY_MATRIX.csv` |
| MITIGATION_MATRIX.csv | ✅ | `docs/security/MITIGATION_MATRIX.csv` |
| RESEARCH_HYPOTHESES.md | ✅ | `docs/security/RESEARCH_HYPOTHESES.md` |
| LAB_VALIDATION_PLAN.md | ✅ | `docs/security/LAB_VALIDATION_PLAN.md` |
| INTEGRATION_CONTRACT.md | ✅ | `docs/security/INTEGRATION_CONTRACT.md` |
| TRACK_C_HANDOFF.md | ✅ | this file |
| Machine-readable vuln catalog | ✅ | `docs/security/catalog/vulnerabilities.json` |
| Versioned security-event schema | ✅ | `docs/security/catalog/schema/security_event.schema.json` |
| Known-key crypto validation framework | ✅ | `src/security/` (AES KAT + KSG iface) |
| Synthetic security-event fixtures | ✅ | `testdata/security/fixtures/` |
| Automated regression tests | ✅ | `tests/security/` (32) + C harness (13) |
| Research source registry | ✅ | `research/SOURCE_REGISTRY.md` |
| Reproducible research report | ✅ | `tools/security/research_report.py` → generated md |

## 3. Per-phase summary

### C0 — Foundation
- **Studied:** repo state; established branch, boundaries, evidence scheme.
- **Implemented:** directory structure, source registry, 6-level evidence scheme.
- **Verified:** n/a (foundational).

### C1 — Standards & architecture
- **Studied:** TS 100 392-7 **V4.2.1** (full text), EN 300 392-2 V3.8.1,
  EN 300 396-6 V1.6.1 (bodies read).
- **Implemented:** architecture model (two planes, class model, TAA1, key
  hierarchy, entities), clause-cited cross-reference, key-lifecycle, OTAR,
  passive observability matrix, 6 diagrams.
- **Verified:** clause numbers and Table 4.1 observed directly in V4.2.1.

### C2 — Vulnerability KB
- **Studied:** Midnight Blue 2023/2025 pages + blog; NVD records (API, 2026-12-09).
- **Implemented:** MB2023/MB2025 docs, crypto-algorithms doc, 2 CSV matrices,
  machine-readable catalog (11 vulns + 12 device findings).
- **Verified:** JSON + CSV well-formedness; NVD CVSS/CWE transcribed; 2025 IDs
  recorded as **absent from NVD** (SOURCE-DOCUMENTED only).

### C3 — Crypto reference validation (C)
- **Studied:** FIPS-197; the weakness classes behind the CVEs.
- **Implemented:** AES-128, generic KSG iface (refuses TEA), toy property models,
  KAT harness.
- **Verified:** **13/13** — AES matches FIPS-197 App.B & C.1; property models and
  the E2EE 56-bit reduction demonstrate their classes; TEA1..7 UNSUPPORTED.

### C4 — Passive analysis engine (Python)
- **Studied:** observability constraints; policy ambiguities.
- **Implemented:** event schema v1.0.0, fail-closed loader, engine with 9
  evidence-tagged rules, transitions, unavailable reporting, text/JSON reports,
  CLI; redaction of rejected-record content.
- **Verified:** **20 tests** incl. a self-caught secret-leak via the invariant
  suite; healthy=0 / risky≥6 / weak-E2EE=critical.

### C5 — Independent research
- **Studied:** auth state machine (cl.4.4.1); replay/downgrade angles.
- **Implemented:** hypothesis register (H-1..H-10), auth→DCK FSM model, seeded
  property tests, offline parser fuzzer.
- **Verified:** **+12 tests** (32 total); fuzzer clean over 8000+ iterations;
  CVE-2022-24400 shape reproduced in the model, mutual auth resists it.

### C6 — Integration & handoff
- **Implemented:** integration contract (schema-only coupling), lab validation
  plan (offline-now / hardware-pending cards), reproducible report generator,
  this handoff.

## 4. Outstanding questions
- Exact technical content of ETSI's 2023 AIE fix vs V4.2.1 cl.6 IV (H-7).
- Provenance of TEA set B / X-keys: V4.1.1 vs V4.2.1 (needs V4.1.1 body).
- Per-implementation key binding across AIE algorithms (H-4 / CVE-2025-52943).
- Independent confirmation of CVE-2025-52940..52944 by a CVE authority (absent
  from NVD on 2026-12-09) and the specific NCSC-NL advisory references.
- TEA2/TEA3/TEA5/TEA6 internals (restricted; `UNKNOWN`); TAA2 design.

## 5. Dependencies on Tracks A/B
- Track C is **decoupled**: it needs only `security_event` JSONL (schema v1.0.0)
  via the adapter described in [`INTEGRATION_CONTRACT.md`](INTEGRATION_CONTRACT.md).
- From **Track B**: decoded PDU → event-field mapping (classes, KSG number, OTAR
  identifiers/versions, auth PDUs). From **Track A**: framing/timing context and
  cell/broadcast ids.
- Track C imposes **no** crypto dependency on A/B and performs no RF/active steps.

## 6. Recommended next experiments (offline-first)
1. Parse V4.1.1 body → true clause-diff vs V4.2.1 (settles H-7/H-8 provenance).
2. Build the A/B→event adapter against a handful of Track B decoded PDUs and run
   the engine end-to-end on synthetic decodes.
3. Add a downgrade/negotiation fixture family and an engine rule for it (H-8).
4. Read `[MB-SEPURA]` and the USENIX/BH papers; fold device-E2EE specifics into
   the vendor catalog; refresh NVD status of the 2025 CVEs.
5. When an authorized lab is available, execute cards L-1..L-5
   ([`LAB_VALIDATION_PLAN.md`](LAB_VALIDATION_PLAN.md)) to move hypotheses toward
   `LAB-OBSERVATION`.

## 7. Repository hygiene / ground rules honored
- Dedicated branch; no edits to Track A/B paths; no force-push; no merge to main.
- Only synthetic data committed; `.gitignore` guards against keys/captures.
- Every doc tags evidence; no fabricated ETSI clauses; no fabricated test results;
  passive vs active, ciphertext vs keystream vs key, and effective-strength vs
  key-recovery kept strictly distinct.
