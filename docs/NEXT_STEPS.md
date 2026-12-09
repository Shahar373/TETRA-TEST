# Integration roadmap

The first three integration gates below now have software fixture coverage.
See [Phase 3 reference results](PHASE3_REFERENCE.md) for verification and
the remaining equipment checkpoint.
[Offline IQ evidence and commands](SYNTHETIC_IQ.md) cover the path from
complex samples to independently checked decoder outputs.

| Stage | Status | Acceptance evidence |
| --- | --- | --- |
| 0–3 | Verified on offline fixtures | Upstream audit and pins, deterministic Type 5 replay, per-block CRCs and Track B reference integration |
| 4 | Verified on synthetic IQ | Windowed π/4-DQPSK path recovers exact golden Type 5 bits and both expected SYSINFO PDUs |
| 5 | Verified on synthetic IQ | SYNC acquisition without a reference window, with training, boundary and BSCH CRC checks |
| 6 | Verified on synthetic IQ | Fractional sample-rate conversion and exact recovered Type 5 bits at 96, 250 and 1,000 kS/s |
| 7 | Software ready, SDR verification pending | Lab replay has synthetic end-to-end coverage. Close with an approved plaintext lab recording and independently recorded broadcast expectations. |
| 8 | Pending | Reproduce the same approved capture and golden corpus on local WSL2 and Raspberry Pi 5. Compare normalized bits, CRCs and verdicts. |

## Prior integration plan

The current integration can identify continuous downlink SYNC bursts
in an offline Type 5 hard-bit fixture, compare upstream CRC evidence at
exact coordinates, and check which SYSINFO payloads appear against
an independently constructed expectation. That boundary gives the
standards track a reproducible input for BSCH reference decoding.
The reviewed Track B revision passed all 36 vectors in its standalone
runner locally. The main decoder workflow now includes the BSCH reference.

| Order | Work | Acceptance evidence |
| --- | --- | --- |
| 1 | Connect the Track B BSCH reference through a small adapter. Pass the 120 meaningful Type 5 bits from the approved fixture and attach the Track B Type 1/CRC result to the existing coordinate and fixture provenance. | Track B and both upstream decoder results agree on shared clean BSCHs. A rejected or missing block retains its evidence. Retain separate channel CRC and protocol validation states. |
| 2 | Feed CRC-accepted public or approved synthetic 60-bit BSCH payloads to Track B's versioned SYNC parser. | Expected timing counters and the D-MLE-SYNC boundary are correct on independent vectors. Reserved fields, incomplete blocks and unknown revision handling have tests. |
| 3 | Expand clear control coverage to one documented normal-downlink block layout and one bounded clear LLC path. | Per-stage bit counts, channel and coordinates are validated against ETSI and golden vectors. Unknown or protected payloads remain opaque. |
| 4 | Verify Ubuntu/WSL2 and Raspberry Pi 5 ARM64 replay parity before expanding hardware workflows. | Matching normalized Type 1 bits, CRC statuses and comparison verdicts across platforms on the same fixture corpus. Record binary and software identities per run. |
| 5 | Connect separately licensed, offline speech and data references on approved vectors. | TCH/S bit count, BFI, sample duration and codec provenance are explicit. For clear data, verify the transport envelope through one synthetic application fixture and preserve unrecognized payloads. |

The Track B stage-record schema is a proposed interchange. Reuse its
existing BSCH and SYNC implementations after reviewing their source and
terms, and map the smallest set of provenance fields required at the
boundary. Keep the independent implementations available as separate
references for a disagreement. The security track's configuration
model and advisory review remain separate from clear payload
interpretation.

[Track B handoff at the reviewed revision](https://github.com/Shahar373/TETRA-TEST/blob/840cd5169fd837a2eca0d92ee744d1e8b00ac269/docs/research/SESSION_A_HANDOFF.md) ·
[Current Phase 2 evidence](BLOCK_EVIDENCE.md)
