# Upstream capability matrix

**Executed** means the checked-in Phase 1 fixtures exercised the stated
feature. **Source** means the code was inspected. **Unverified** means
the audit established no runnable Phase 1 claim for that feature.

| Capability | osmo-tetra at pin | tetra-kit at pin | Phase 1 |
| --- | --- | --- | --- |
| Continuous TMO downlink SYNC / SCH/HD | Executed | Executed | Native file replay on two synthetic inputs |
| Uplink receive | Unverified. Downlink burst synchronizer in `tetra-rx`. | Unverified. Downlink decoder. | Unsupported |
| DMO, TEDS, discontinuous downlink | Unverified | Unverified | Unsupported |
| Unpacked hard-bit file | Executed. One byte per bit with `tetra-rx FILE`. | Executed. One byte per bit with `decoder -i FILE`. | Shared Type 5 input |
| Packed hard bits | Conversion utilities available by source | Source. `-P`. | Unsupported at decoder boundary |
| Complex baseband / live front end | GNU Radio and demodulation scripts by source | GNU Radio flowgraphs by source | Outside Phase 1 |
| Channel coding and error detection | Executed on fixture, CRC residue printed | Executed on fixture, CRC-gated payload visible | Upstream CRC evidence marked by kind. Independent Type 2 CRC in reference mode. |
| Type 1 intermediate payload | Executed. SB2 log plus broadcast output. | Executed. SYSINFO debug PDU. | Exactly 124 bits for the supported extraction path |
| Additional intermediate data | Source. Many diagnostic statements gated by debug macros. | Executed. Debug includes selected lower and upper stages. | Native text and source line provenance |
| MAC, LLC, MLE, Layer 3 | Source. Selected paths in C. | Source. Selected paths in C++. | Independent MAC SYSINFO and selected raw MLE fields |
| UDP, GSMTAP and reports | Source. GSMTAP and optional disk dumps. | Source. UDP JSON, experimental Wireshark output. | Diagnostic stdout and stderr retained |
| Speech/codec integration | Source. External ETSI codec and patches. | Source. Separate recorder and codec. | Outside Phase 1 |
| Security processing | Upstream source contains optional cryptography and key configuration | Source distinguishes encryption markers and selected MM messages | Abstract security reference and opaque handling of encrypted fixtures |
| Upstream tests | Native CRC and convolutional utilities executed | `make test` blocked by missing `test.o` source | Independent pytest and CTest tests |

[Source-level audit and exact pins](UPSTREAM_AUDIT.md)
