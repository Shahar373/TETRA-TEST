# Edition comparison

| Item | Prior edition | Baseline or current published edition | Evidence and consequence |
|---|---|---|---|
| V+D air interface | V2.3.2 (2001-03) | V3.8.1 (2016-08) | Compare §§5 and 8. The older specification describes the phase-modulated path and older channel set. V3.8.1 adds later profiles with D8PSK/QAM, separate logical channels, and multiple coding families. |
| V+D air interface | V3.4.1 (2010-08) | V3.8.1 (2016-08) | V3.4.1 already contains TEDS-era profile changes. Both editions retain the core BSCH block sequence in §8.3.1.2. The reference fixture scope remains the V3.8.1 TMO narrowband BSCH. |
| SYNC system code | V2-era value 2 | V3-era value 3 | V3.8.1 Table 21.76 maps code 2 to V2.3.2–V2.6.1 and code 3 to V3.1.1 through V3.8.1. Later enhancement does not require a new wire value. |
| Speech codec | Published V1.3.1 (2005-01), draft V1.3.2 (2024-10) | Published V1.3.3 (2025-02) | §§4 and 8 retain 137 source bits, 240 PCM samples and a serial BFI word. The V1.3.3 annex attachment and the historical archive are separate artifacts. Passing the 2005 ACELP vectors is direct evidence for the tested build. |
| Conformance | ETS 300 394-2-1–2-4 (1998), EN 300 394-1 V3.3.1 (2015) | TS 100 394-1 V4.1.1 and EN 303 758 V1.1.1 (2021) | Separate ATS of a historical air interface from later RF equipment procedures. TS 100 394-1 §1 identifies EN 303 758 for radio methods supporting presumption of conformity. |
| Implementation lineage | Osmocom comments cite V3.2.1 in lower MAC, its codec integration pins V1.3.1 | Study baseline V3.8.1 and tested codec V1.3.3 | Equivalent equations in reviewed components allow a targeted differential check. Whole-release compatibility needs separate evidence. |

The archived V1.3.2 PDF explicitly labels itself a draft. Publication status and the document hash apply to the exact artifact in the manifest. Change-history tables in the air-interface editions contain change request identifiers and affected clauses. For example, the V3.8.1 history records CR 144 for PCOMP inclusion and CR 316 for TL-SDU windowing effects on SNDCP segmentation. Generalize only after comparing the actual field tables and procedures.

[Standards index](STANDARDS_INDEX.md) · [Decoder mapping](../../docs/research/ETSI_TO_SOURCE_MAP.md)
