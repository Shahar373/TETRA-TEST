# Open implementation and verification work

| Gap | Current state | Evidence needed |
|---|---|---|
| Type-5 extraction | Starts from normalized BSCH fixture | Approved synchronized synthetic burst with training boundaries and TX direction pinned |
| AACH, BNCH, SCH, uplink | Standards and source map only | Independent channel vectors for each coding family and slot mapping |
| LLC FCS and link state | BL-UDATA no-FCS covered | Independent FCS vectors, acknowledged basic and advanced link traces |
| Mobility and call state | Catalogue only | Paired uplink/downlink fixtures, no live identities |
| SDS-TL data transport and encodings | Preserve envelope, PID and opaque payload; ISO-8859 simple text verified | Independent transport framing, feedback and multilingual 7-bit/UCS-2 cases |
| SNDCP | SN-UNITDATA header and bounded opaque payload | Context lifecycle, acknowledged segmentation, packet reassembly and compression vectors |
| Voice | External codec matched Annex B/C offline | Homing and device-facing RF steps; separate frame-stealing/BFI impairment campaign and AMR validation |
| DMO and TEDS | Standards indexed; no executable decoder | Mode-specific contracts, official or independent channel vectors |
| Security | Defensive model and opaque fixtures tested | Validated provenance transfer and approved equipment configuration test evidence |

[Coverage report](COVERAGE_REPORT.md)
