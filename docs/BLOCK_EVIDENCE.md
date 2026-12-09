# Phase 2 continuous downlink block evidence

The patched build emits receive-side metadata for synchronization
bursts. It records validation outcomes from the existing decoder CRC
functions. The build verifies each patch hash from the upstream pin
manifest, applies the patch to an archived checkout in the build
directory, and records the binary hash and patch hash in its build
attestation. Decoder algorithms and the two submodule pins are
unchanged.

## Coordinate contract

The adapter records the decoder's absolute, zero-based SYNC burst
offset in the fixture's Type 5 bit stream. The encoded input offset
is the burst offset plus the offset in the table below.

| Block ordinal | Channel used in the report | Offset within the burst | Encoded Type 5 bits | Type 1 bits |
| --- | --- | --- | --- | --- |
| 1 | BSCH | 94 | 120 | 60 |
| 2 | SCH/HD | 282 | 216 | 124 |

SCH/HD denotes the bearer for the second block in this continuous
downlink SYNC layout. The record does not infer whether an
unavailable MAC payload contained SYSINFO. The Bit Inspector and
SYSINFO parser continue to use the Type 1 payload emitted by the
decoder. [ETSI EN 300 392-2 V2.3.2 §9.4.4.2.6, table 22](https://www.etsi.org/deliver/etsi_en/300300_300399/30039202/02.03.02_60/en_30039202v020302p.pdf#page=84)

## Exports and comparison

Each `blocks.jsonl` record has contract version 1, a fixture and
run identity, the decoder revision, physical coordinates, bit
lengths, a CRC result and a diagnostic source line. Failed blocks
contribute CRC metadata only. The existing `records.jsonl` retains
the Phase 1 record structure and adds a coordinate inside the
existing upstream-detail object when a decoded SYSINFO is linked
to a passing second block.

The optional `block_evidence` field in `summary.json` contains the
count, SHA-256, and differential CRC results ordered by coordinate.
The report command verifies the sidecar and recomputes the CRC
pairings. A common CRC failure is agreement on rejection. A
missing observation at a coordinate is incomplete. A conflicting
CRC at a common coordinate makes the differential run fail.
A missing acquisition observation can coexist with a passing
independent SYSINFO check.

The multi-message fixture uses `expected_sysinfo`, an ordered list
of exact Type 1 bit strings with expected burst offsets. Stock Phase 1
executables remain usable with the older single-message expectations.
A multi-message run from a stock build is inconclusive because its
absolute offsets are unavailable. Older run directories remain readable
by this CLI.

## Reproduce

```sh
tools/build-upstreams
tetra-test compare tests/vectors/downlink-multi-sysinfo.json --out runs/blocks
tetra-test report runs/blocks
```

The synthetic multi-message fixture has a 23-bit prefix, two distinct
expected SYSINFO PDUs and a partial final burst. Both decoders matched
the expected payloads at offsets 1043 and 2063. The pair produced
18 per-decoder block observations, eight paired CRC agreements, zero
CRC disagreements and two unpaired blocks at offset 23. osmo-tetra
used that first burst for acquisition. Neither decoder reported the
trailing partial burst as complete.

The verified trace covers SYNC bursts in offline continuous downlink
hard-bit input. CRC evidence comes from the decoder. Other burst
types and ARM64 runtime parity remain open. Further work can extend
the corpus and cover additional conformance definitions using the same
provenance model.
