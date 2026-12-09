# Session A handoff

The Track B code lives under `research/` and its technical notes under `docs/research/`. Its branch starts from the common initialization commit `a542b04c509d78a42fd86326285d9fbb0fa77a71`. Use the proposed stage-record schema to decide adapter field names before incorporating the code.

| First integration task | Input and output | Verification |
|---|---|---|
| Normalize a BSCH block | 120 meaningful type-5 bits in channel stream order → 60 type-1 bits plus CRC, ambiguity and path distance | Four generated BSCH vectors and the pinned upstream comparisons |
| Feed a SYNC parser | A validated, explicitly approved public or lab 60-bit SYNC block → structured MAC fields and a nested MLE record | Expected timing counters and 29-bit D-MLE-SYNC boundary |
| Support plaintext fixture replays | PDU name, layer-specific meaningful bits without outer elements, direction and protection provenance → JSON fields or opaque record | Conditional fields, bounds, unknown PIDs, opaque security fixtures |
| Compare speech behind an optional interface | Approved TCH/S serial record or ETSI reference fixture → external codec output | Annex B/C offline comparisons with measured BFI, samples and duration |

Use `python -B -m research.cli vectors` as the standalone fixture gate and `research/protocol/schema/stage-record-v1.json` as proposed interchange. Preserve direction, TDMA context and the original bit span before calling a parser. Reject unbounded slice inference and record a missing protocol discriminator only when the upstream export declares the input as post-MLE. Export only the licence-cleared runtime components that the integrated project needs. The external voice runner needs original ETSI ZIPs and a compiler on the lab host.

[Integration contract](INTEGRATION_CONTRACT.md) · [Full research handoff](RESEARCH_HANDOFF.md)
