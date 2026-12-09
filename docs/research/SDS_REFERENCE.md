# Short Data Service

EN 300 392-2 §13 defines the service, §§14.7–14.8 define the U/D CMCE messages, and §29 defines SDS-TL and several application formats. Status is a separate 16-bit pre-coded value. Status 0 is the emergency status, 31744–32767 are tied to SDS-TL short reports, and 32768–65535 are available for network/user definitions (§14.8.34). The fixtures use synthetic identifiers and a user-defined status.

| SDTI | Payload | Reference behaviour |
|---|---|---|
| 0 | 16 bits, user-defined type 1 | Preserve exact binary. |
| 1 | 32 bits, user-defined type 2 | Preserve exact binary. |
| 2 | 64 bits, user-defined type 3 | Preserve exact binary. |
| 3 | 11-bit length preceding 0–2047 type-4 payload bits | Preserve length, binary and recognized simple text. |

D-SDS-DATA §14.7.1.10 combines CPTI, conditional SSI or TSI extension, SDTI, applicable data and an Annex E O-bit. The standalone decoder preserves extension IDs/lengths and bodies. Application interpretation happens only within the bounded type-4 field. PID values below 128 omit SDS-TL transport, while 128–255 use the §29 transport protocol. PID 8 is an explicitly E2EE payload and stays opaque. PIDs 2 and 9 are the implemented simple text application. Unimplemented transport and unknown applications remain identified and preserved. Additional application specs linked from §29 include LIP and managed DMO; their native fields are outside the parser subset.

Example using an approved fixture file in textual hex form:

```bash
python -B -m research.cli data @fixture.hex --encoding hex --bits 101 --pdu D-SDS-DATA --protection plaintext_lab --format json
```

Choose the actual bit count from fixture metadata. The CLI can emit the original normalized PDU as binary digits or hexadecimal and known text as Unicode.

[Text encoding](DATA_ENCODING.md) · [Packet data](PACKET_DATA.md)
