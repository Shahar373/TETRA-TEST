# TETRA-TEST Track B handoff

Track B delivers an independent, offline reference for the first stages that can be verified separately. It starts at normalized fixtures and decodes TMO BSCH, SYNC/D-MLE-SYNC, BL-UDATA without FCS, D-STATUS, D-SDS-DATA, SDS simple text and the SN-UNITDATA envelope. The voice harness separately builds the official ACELP attachments and compares against official files. AIE and endpoint-protected content remain opaque under the proposed metadata contract.

## Standards basis

| Document | Edition used | Role |
|---|---|---|
| EN 300 392-1 | V1.6.1 (2020-04) | Network design |
| EN 300 392-2 | V3.8.1 (2016-08); compared with V2.3.2 (2001-03) and V3.4.1 (2010-08) | Air interface, normative bitfields and independent coding fixtures |
| EN 300 392-7 | V3.5.1 (2019-07) | AIE, authentication and security policy |
| EN 300 395-1 and -3 | V1.2.1 (both 2005-01) | Speech interfaces and test functions |
| EN 300 395-2 | V1.3.3 (2025-02); compared with V1.3.1 (2005-01) and V1.3.2 draft (2024-10) | ACELP and reference implementation |
| EN 300 395-4 | V1.3.1 (2005-06) | ACELP conformance/reference vectors |
| EN 300 396 parts 1, 2, 3, 4, 5, 6, 7, 10 | V1.2.1, V1.4.1, V1.4.1, V1.4.1, V1.3.1, V1.6.1, V1.2.1, V1.1.2 respectively | DMO design, protocol, repeater, gateway and security |
| EN 300 394-1 / TS 100 394-1 / EN 303 758 | V3.3.1 (2015-04) / V4.1.1 (2021-03) / V1.1.1 (2021-07) | Test methodology and RF measurements |
| ETS 300 394-2-1 through -2-4 | Edition 1 (1998-02) | Historical protocol conformance |
| TR 100 392-17 series and supporting ETSI documents | See linked manifest | Release inventory, dependencies and cross-checks |

The index covers 34 official PDF files including historical editions, release inventories and one draft. SHA-256 was computed on each download and rechecked. The manifest contains download URLs, dates, publication status, selected clauses, dependencies and release catalogue matches.

[Standards index and manifest](../../research/etsi/STANDARDS_INDEX.md)

## Implementation and evidence

| Deliverable | Result |
|---|---|
| Bit reader and schema | Offset-aware reads, MSB/LSB and signed/unsigned fields, bounds, and a verified 7-layout/44-field registry with conditional widths. |
| Channel reference | BSCH descramble → deinterleave → erasure-aware hard-decision trellis → CRC. Four independent vectors, including one incorrect CRC and a corrected bit error. |
| Protocol and data | Plaintext subset named above, nested MLE, Annex E optional envelope, original normalized bytes and supported application text. SNDCP envelope preserves N-PDU bytes. |
| Voice offline | 5/5 exact Annex B/C comparisons using the V1.3.3 build against V1.3.1 test files. 5,340 source frames, zero BFI, 1,281,600 samples, 160.2 s. Two synthetic frames with one BFI produced the expected 480 samples. |
| Voice diagnostic and equipment test | Standalone homing PCM comparison failed (1,920 vs 2,528 bytes). RF/terminal-mode testing and homing continuity remain open. |
| Tests | 28 unit tests and 36 independent synthetic vectors passed. The vector manifest regenerates byte-for-byte. Both pinned upstream BSCH chains passed all four differential fixtures. |
| Integration | Neutral stage record, schema and acceptance sequence supplied to Session A for review. |

## Repository layout and provenance

- `research/etsi/` has indexed documents, hashes and version comparisons.
- `research/protocol/` has field registry and schemas.
- `research/reference/` has Python parser/codec adapters and native upstream differential probes.
- `research/vectors/`, `research/tests/` and `research/cli.py` provide reproducible fixtures and checks.
- `research/coverage.json` holds structured coverage and measured results.
- `docs/research/` contains stage maps, coverage, limitations and the integration proposal.

The track begins at `a542b04c509d78a42fd86326285d9fbb0fa77a71`. Find its checked-out commit with `git rev-parse research/etsi-bitstream`. The two audited upstream hashes are osmo-tetra `59fb603999ca1c0302366e07253fd65b2d1fe7ca` and tetra-kit `7306a08c2dc753de636aaea8187e6ac5a3a99d02`. Their BSCH implementations use distinct Viterbi engines. Speech codebases share ETSI lineage, which limits independence of a future audio cross-check. ETSI artefacts have separate distribution and IPR terms and remain external.

## Remaining questions and integration priorities

1. Confirm transport of bit counts, parent identity, direction, burst context and affirmative plaintext evidence. Connect the checked BSCH type-5 interface first.
2. Exercise the full RF-to-BSCH path using an approved synthetic burst and pin the sampling and bit export conventions. Add explicit paths for AACH, SCH, stealing and uplink when independent vectors are available.
3. Resolve the Annex B homing representation and run a stateful, equipment-facing voice test. Keep the current offline byte matches as a separate gate.
4. Expand vetted data coverage from the SNDCP and SDS envelopes to negotiated contexts, reassembly and SDS-TL transport. Treat DMO/TEDS and optional AMR as separate profiles.

[Reproduction commands](GOLDEN_VECTORS.md) · [Codec results](VOICE_CODEC.md) · [Source audit](ETSI_TO_SOURCE_MAP.md) · [Integration contract](INTEGRATION_CONTRACT.md) · [Session A handoff](SESSION_A_HANDOFF.md)
