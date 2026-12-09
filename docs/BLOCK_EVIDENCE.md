# Phase 2 continuous downlink block evidence

See [Phase 3 reference work](PHASE3_REFERENCE.md) for the added BSCH
reference and continuous normal SCH/F trace.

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

## CRC conformance fixtures

`expected_sync` lists the complete expected SYNC trace inventory for a
clear Type 5 fixture. Each ordered entry identifies its burst offset,
the expected BSCH and SCH/HD CRC status, and the decoders expected to
report it. CRC states describe the synthetic block coding. The
`observed_by` array separately describes bounded acquisition behavior
for the pinned decoders. An extra observation, a missing expected
coordinate in a produced trace, or an unexpected CRC fails the block
check. No trace gives an inconclusive block check.

The run retains these verdicts as `block_checks` in `summary.json`,
alongside payload `golden_checks` and pairwise `block_evidence`.
A pair of decoders agreeing on a CRC can still fail an independent
fixture expectation.

An empty `expected_sysinfo` list is a negative payload expectation.
A decoder passes this check only when its SYNC block trace matches
the fixture and it emits zero SYSINFO payloads. For a nonempty
expectation, a verified block trace with missing SYSINFO is a failure.
Fixtures that omit the new fields use the existing comparison path.

```sh
tetra-test compare tests/vectors/downlink-no-valid-sysinfo.json --out runs/crc-rejections
tetra-test report runs/crc-rejections
```

The negative fixture deliberately gives the final BSCH and SCH/HD
blocks bad outer CRCs before convolutional coding. Both pinned
decoders rejected both blocks at offset 1020 and reported zero
SYSINFO payloads over the run. The fixture exercises integrity and
evidence handling on synthetic bits. [ETSI EN 300 392-2 V2.3.2 §8.2.3.3 and §8.3.2](https://www.etsi.org/deliver/etsi_en/300300_300399/30039202/02.03.02_60/en_30039202v020302p.pdf#page=71)
