# Coverage report

A source review identifies where a feature is implemented. An independent vector tests a specific contract. An upstream differential exercises pinned code. Official Annex B/C fixture results measure an offline codec pipeline, with equipment conformance tracked separately.

| Component | ETSI review | Field definitions | Reference | Unit | Independent | Official | Upstream | Status |
|---|---|---|---|---|---|---|---|---|
| network architecture and releases | reviewed | not applicable | not applicable | not applicable | not applicable | not applicable | not applicable | documented |
| RF timing, modulation and bursts | reviewed | not applicable | unavailable | none | not run | not run | source review | unsupported |
| BSCH lower MAC | reviewed | verified | available | passed | passed | not run | passed | verified subset |
| Other phase-modulated logical channels | reviewed | partial | unavailable | none | not run | not run | source review | unsupported |
| Bit reader and registry | reviewed | verified | available | passed | passed | not applicable | not applicable | verified subset |
| SYNC and D-MLE-SYNC | reviewed | verified | available | passed | passed | not run | source review | verified subset |
| MAC resources and link reassembly | reviewed | partial | unavailable | none | not run | not run | source review | unsupported |
| BL-UDATA without FCS | reviewed | verified | available | passed | passed | not run | source review | verified subset |
| Other LLC and procedures | reviewed | partial | unavailable | none | not run | not run | source review | unsupported |
| Call control, MM and supplementary services | reviewed | partial | unavailable | none | not run | not run | source review | unsupported |
| D-STATUS and D-SDS-DATA | reviewed | verified | available | passed | passed | not run | source review | verified subset |
| SDS simple text | reviewed | verified | available | passed | passed | not run | source review | verified subset |
| SDS-TL transport and other encodings | reviewed | partial | unavailable | none | not run | not run | source review | unsupported |
| SN-UNITDATA | reviewed | verified | available | passed | passed | not run | source review | verified subset |
| Stateful SNDCP and IP | reviewed | partial | unavailable | none | not run | not run | source review | unsupported |
| Security metadata | reviewed | partial | available | passed | passed | not run | not applicable | verified subset |
| ACELP | reviewed | verified | external adapter | passed | passed | offline vectors passed | source review | verified subset |
| ACELP homing/equipment conformance | reviewed | partial | external adapter | none | not run | diagnostic mismatch and rf not run | not run | blocked |
| AMR speech | identified | unknown | unavailable | none | not run | not run | unknown | unsupported |
| DMO | reviewed | unknown | unavailable | none | not run | not run | unknown | unsupported |
| TEDS and QAM | reviewed | partial | unavailable | none | not run | not run | unknown | unsupported |

[Machine-readable coverage](../../research/coverage.json) · [Detailed limitations](IMPLEMENTATION_GAPS.md) · [Handoff](RESEARCH_HANDOFF.md)
