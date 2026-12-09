# Decoder coverage matrix

| Component | osmo-tetra | tetra-kit | Standalone Track B |
|---|---|---|---|
| Input, burst sync | Source mapped | Source mapped | Normalized fixture only |
| BSCH hard decisions | 4/4 differential | 4/4 differential | 4/4 independent vectors |
| SYNC and D-MLE-SYNC | Static source mapping | Static source mapping | Decodes 60-bit and nested 29-bit records |
| AACH, SCH, traffic routing | Static source mapping | Static source mapping | Documented only |
| Basic LLC | Static source mapping | Static source mapping | BL-UDATA no-FCS envelope |
| Advanced link, reassembly | Partial source pathways found | Partial source pathways found | Documented only |
| CMCE / MM | Message names/dispatch and source pathways | Additional field parsing and report paths | D-STATUS / D-SDS only |
| SDS | Type mapping observed | Type-4 application paths observed | Plaintext type 1–4 envelopes, simple ISO-8859 text |
| SNDCP | Type map observed | Raw reports observed | SN-UNITDATA envelope only |
| ACELP | External ETSI path via patches | Internal C++ backend and ETSI-based C tree | V1.3.3 external codec with exact annex comparisons |
| QAM/TEDS, DMO and AMR | Full support unverified | Full support unverified | Documented, executable support pending |

Packet, voice and MAC details here describe observed entry points at the pinned hashes. The comparison makes no claim for upstream live operation or complete standards conformance.

[Source symbols and exact revisions](ETSI_TO_SOURCE_MAP.md)
