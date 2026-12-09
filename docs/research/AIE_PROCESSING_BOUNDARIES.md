# AIE processing boundaries

| Representation | What can be validated | Record behaviour |
|---|---|---|
| Samples, symbols, modulation bits | Timing, synchronizer, training, block extraction | `processing_stage` identifies the handoff. `protection=unknown` is valid. |
| Type-5/4/3/2 channel bits | Reversal of public scrambling/interleaving and FEC, CRC when defined | Report channel validation independently. |
| Channel-decoded type-1 bits | Channel payload length; permitted public structure where specifically established | Preserve payload and channel metadata. |
| Explicit plaintext laboratory PDU | Field lengths, direction, discriminators and supported application semantics | Allow named reference parsers with `protection=plaintext_lab`. |
| Ciphertext or unknown status | Provenance and exact length; independently observed validation fields | Keep protected bytes opaque. No content fields are returned. |
| SDS application E2EE | Outer explicit plaintext envelope and PID 8 | Label the nested content `opaque_e2ee` even if the outer PDU was approved plaintext. |

EN 300 392-7 §§6.4–6.5 specifies logical channel and PDU associations and how to identify the signalling protection state. It also distinguishes Class 1, 2 and 3 and downlink/uplink handling. EN 300 392-2 §8 describes coding below that separation. A positive CRC/FCS does not assert authentication or plaintext. Any caller supplying a plaintext label must have independent provenance from its scoped lab fixture or test adapter.

[Security architecture](SECURITY_ARCHITECTURE.md) · [Integration contract](INTEGRATION_CONTRACT.md)
