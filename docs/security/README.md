# TETRA Security Research — Documentation Index (Track C)

All claims are tagged with an evidence class
([`evidence/EVIDENCE_CLASSIFICATION.md`](evidence/EVIDENCE_CLASSIFICATION.md)).
Sources are in [`../../research/SOURCE_REGISTRY.md`](../../research/SOURCE_REGISTRY.md).

## Architecture & standards (Phase C1)
- [`SECURITY_ARCHITECTURE.md`](SECURITY_ARCHITECTURE.md) — independent model of TETRA security architecture, classes, AIE, E2EE, authentication, entities.
- [`ETSI_SECURITY_CROSS_REFERENCE.md`](ETSI_SECURITY_CROSS_REFERENCE.md) — clause-level map of TS 100 392-7 V4.2.1 and revision comparison.
- [`KEY_LIFECYCLE.md`](KEY_LIFECYCLE.md) — K/SCK/DCK/CCK/GCK/GSKO/MGCK/ECK/E2EE lifecycle.
- [`OTAR_RESEARCH.md`](OTAR_RESEARCH.md) — Over-The-Air Rekeying protocol functions and observability.
- [`PASSIVE_OBSERVABILITY_MATRIX.md`](PASSIVE_OBSERVABILITY_MATRIX.md) — what a passive observer can/cannot learn.

## Cryptography & vulnerabilities (Phase C2/C3)
- [`CRYPTOGRAPHIC_ALGORITHMS.md`](CRYPTOGRAPHIC_ALGORITHMS.md) — TEA1–7, TAA1/TAA2 families.
- [`MIDNIGHT_BLUE_2023.md`](MIDNIGHT_BLUE_2023.md) — TETRA:BURST (5 CVEs + device findings).
- [`MIDNIGHT_BLUE_2025.md`](MIDNIGHT_BLUE_2025.md) — 2TETRA:2BURST (E2EE + standard-level).
- [`VULNERABILITY_MATRIX.csv`](VULNERABILITY_MATRIX.csv) — structured vuln table.
- [`MITIGATION_MATRIX.csv`](MITIGATION_MATRIX.csv) — mitigations vs evidence.
- [`catalog/vulnerabilities.json`](catalog/vulnerabilities.json) — machine-readable catalog.

## Engine, schema & research (Phase C4/C5)
- [`catalog/schema/security_event.schema.json`](catalog/schema/security_event.schema.json) — versioned event schema.
- [`RESEARCH_HYPOTHESES.md`](RESEARCH_HYPOTHESES.md) — hypothesis register.

## Plans & handoff (Phase C6)
- [`LAB_VALIDATION_PLAN.md`](LAB_VALIDATION_PLAN.md) — reproducible experimental framework.
- [`INTEGRATION_CONTRACT.md`](INTEGRATION_CONTRACT.md) — interface for Tracks A/B.
- [`TRACK_C_HANDOFF.md`](TRACK_C_HANDOFF.md) — engineering handoff + status.
