# PHY bitstream

```mermaid
flowchart TD
  IQ["Complex I/Q"] --> SYM["Timing, carrier and symbol decisions"]
  SYM --> BURST["Differential bits and burst synchronization"]
  BURST --> BLOCK["Logical-channel type-5 blocks"]
  BLOCK --> FEC["Descramble, deinterleave, decode, check"]
  FEC --> BOUND["Type-1 bits with protection evidence"]
  BOUND --> CTRL["Plaintext MAC, LLC and Layer 3"]
  BOUND --> VOICE["Approved TCH/S speech path"]
  BOUND --> OPAQUE["Opaque protected or unknown payload"]
  CTRL --> DATA["SDS application or SNDCP metadata"]
  VOICE --> PCM["ACELP PCM"]
```

| Stage | Input → output | Check and applicability | Normative anchor |
|---|---|---|---|
| Timing and pulse shape | Complex samples → complex symbol decisions, with implementation-specific samples/symbol | Carrier/timing error, filter response, synchronization confidence. Phase and QAM modes need their own reference. | AI §§5.5–5.7, 5.9–5.11, 6–7 |
| Mapping | Phase differences → 2 ordered bits for π/4-DQPSK or 3 for π/8-D8PSK | 18 ksym/s in either phase mode, gross 36 or 54 kbit/s. DQPSK pairs 00, 01, 11, 10 map to +π/4, +3π/4, −3π/4, −π/4. | AI §§5.3–5.4 |
| QAM path | 4/16/64-QAM → 2/4/6 bits per subcarrier symbol before overhead | 2,400 sym/s per subcarrier, 8/16/32/48 subcarriers. Use the appropriate pilots and burst layout. | AI §§5.9–5.13, 9.4 |
| Burst framing | Modulation bits in time order → selected logical channel and block(s) | Training/sync matches, direction, slot/frame state, normal vs stealing. Phase timeslot spans 255 symbol periods. A DQPSK downlink slot spans 510 bit positions including overhead. | AI §§7, 9.3–9.5 |
| Channel recovery | Type-5 block(s) → type-1 bits and error metadata | Per-channel lengths, CRC/FCS when defined, tail and path metadata. For BSCH see the 120→60 standalone path. | AI §8, EN 300 395-2 §§5–6 |
| Protocol | Upper MAC data → layer-specific PDUs | Independent lengths and discriminators. Layouts in Annex E transmit each field MSB first before interleaving. | AI §§14, 16, 18, 21–23, 28–29 and Annex E |

Raw RF bytes, soft bits and one-bit-per-byte streams require an explicit adapter. Our CLI takes normalized fixtures where binary text is in stream order. GitHub source mapping compares upstream bit ingestion and lower MAC internals. RF/clock recovery, burst slicing and QAM extraction remain outside the standalone executable.

[TDMA](TDMA_STRUCTURE.md) · [Channel coding](CHANNEL_CODING.md) · [Upstream map](ETSI_TO_SOURCE_MAP.md)
