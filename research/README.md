# Track C — TETRA Security, Cryptography, Key Management & Vulnerability Research

This directory tree is the working area of **Research Track C**, the independent
security and cryptographic research team for the TETRA-TEST project. It is
developed on the branch `research/track-c-security` and is kept separate from:

- **Track A** — osmo-tetra / tetra-kit integration, DSP, receiver architecture.
- **Track B** — ETSI protocol bit-level analysis, voice/data decoding.

Track C does **not** build a decoder. It builds an **evidence-driven model** of
TETRA security: a standards cross-reference, a vulnerability knowledge base, a
cryptographic *property* validation harness, and an **offline** passive security
analysis engine that will one day consume normalized protocol records from
Tracks A and B.

## Where things live

| Path | Contents |
|------|----------|
| `docs/security/` | All prose deliverables (architecture, ETSI cross-ref, vuln KB, matrices, plans, handoff). |
| `docs/security/catalog/` | Machine-readable vulnerability catalog + security-event JSON schema. |
| `research/security/` | Working notes, boundaries, hypothesis register support material. |
| `research/cryptography/` | Cryptographic reference notes and test-vector provenance. |
| `src/security/` | Portable C: validated reference primitive (AES-128) + security-property models. |
| `tools/security/` | Python: passive security analysis engine + research tooling. |
| `tests/security/` | Automated regression tests (C KATs via `make`, Python via `pytest`). |
| `testdata/security/` | Synthetic fixtures and public test vectors. **No real keys or captures.** |

## Scope and authorization (read this first)

See [`research/security/RESEARCH_BOUNDARIES.md`](security/RESEARCH_BOUNDARIES.md).

In short:

- The research environment is an **isolated, authorized laboratory** using
  **synthetic identities, laboratory-owned equipment, known test keys and
  reproducible test vectors**.
- This repository contains **no operational exploitation tooling**, no
  interception tooling, no secret-extraction tooling, and no real-network
  key-recovery tooling. Where a security *weakness* can be demonstrated with a
  deliberately simplified toy model, that is what is used.
- Every technical conclusion is tagged with an **evidence class** (see
  [`docs/security/evidence/EVIDENCE_CLASSIFICATION.md`](../docs/security/evidence/EVIDENCE_CLASSIFICATION.md)).
  A passing test suite proves a property of *this code and these fixtures*. It
  does **not** prove that any real-world network is secure or insecure.

## Reproducing the work

From the repository root:

```sh
make -C src/security test     # build + run the C reference/KAT validation
python3 -m pytest tests/security -q   # run the Python analysis-engine tests
python3 tools/security/research_report.py   # regenerate the reproducible report
```

See [`docs/security/TRACK_C_HANDOFF.md`](../docs/security/TRACK_C_HANDOFF.md) for
the full build/test matrix and the current state of every deliverable.
