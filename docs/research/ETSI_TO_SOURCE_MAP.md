# ETSI to upstream source mapping

| Source tree | Exact revision |
|---|---|
| [osmocom/osmo-tetra](https://github.com/osmocom/osmo-tetra/tree/59fb603999ca1c0302366e07253fd65b2d1fe7ca) | `59fb603999ca1c0302366e07253fd65b2d1fe7ca` |
| [sct-wavelab/tetra-kit](https://github.com/sct-wavelab/tetra-kit/tree/7306a08c2dc753de636aaea8187e6ac5a3a99d02) | `7306a08c2dc753de636aaea8187e6ac5a3a99d02` |

| ETSI requirement | osmo-tetra location | tetra-kit location | Observation |
|---|---|---|---|
| AI §§5, 7, 9 burst acquisition and phase stream | `src/phy/tetra_burst_sync.c` / `tetra_burst_sync_in`, `src/phy/tetra_burst.c` / `tetra_burst_rx_cb` | `decoder/decoder.cc` / `TetraDecoder::rxSymbol / TetraDecoder::processFrame`, `decoder/mac/mac.cc` / `Mac::serviceLowerMac` | Source mapped. Upstream probes start after extraction. |
| AI §8.2.5 descramble | `src/lower_mac/tetra_scramb.c` / `tetra_scramb_bits` | `decoder/mac/coding.cc` / `Mac::descramble` | Same specified feedback, shift orientation and bitwise XOR. Lineage beyond shared equations unproven. BSCH differential pass. |
| AI §§8.2.3.1, 8.2.4 interleave/RCPC | `src/lower_mac/tetra_interleave.c` / `block_deinterleave`, `tetra_conv_enc.c` / `tetra_rcpc_depunct`, `viterbi_cch.c` / `conv_cch_decode` | `decoder/mac/coding.cc` / `Mac::deinterleave`, `Mac::depuncture23`, `Mac::viterbiDecode1614` | Distinct trellis code bases. Osmocom delegates to libosmocore while tetra-kit uses a Min Xu Viterbi implementation adapted for erasure metrics. BSCH differential pass. |
| AI §§8.2.3.3, 8.3.1.2 BSCH CRC and block | `src/lower_mac/crc_simple.c` / `crc16_ccitt_bits`, `tetra_lower_mac.c` BSCH parameter table and residual check | `decoder/mac/mac.cc` / `Mac::serviceLowerMac`, `coding.cc` / `Mac::checkCrc16Ccitt` | Both compare the CRC residue over 76 bits; independent reference compares the reconstructed CRC bits. Four fixture results matched. |
| AI §§21, 23 MAC and SYNC | `src/tetra_upper_mac.c` / `rx_bcast`, `rx_resrc`, `rx_macend`, `src/tetra_mac_pdu.c` | `decoder/mac/mac.cc` / `pduProcessSync`, `pduProcessResource`, `pduProcessMacEnd`, `pduProcessSysinfo` | Static field/procedure mapping only. |
| AI §21.2 and §22 LLC | `src/tetra_llc_pdu.c` / `tetra_llc_pdu_parse`; `src/tetra_llc.c` | `decoder/llc/llc.cc` / `Llc::service` | Both cover basic message dispatch and some AL handling. No full link-state differential. |
| AI §18 and §§14, 16 CMCE/MM | `src/tetra_mle.c` dispatch with `tetra_cmce_pdu.c` and `tetra_mm_pdu.c` type maps | `decoder/mle/mle.cc` / `Mle::service`; `decoder/cmce/cmce.cc`; `decoder/mm/mm.cc` | Source mapped. One cannot infer complete procedure implementation from recognized types. |
| AI §§14.7.1.10, 29 SDS | `src/tetra_mle.c` / CMCE dispatch and `src/tetra_cmce_pdu.c` type names | `decoder/cmce/sds/sds.cc` / `Sds::parseDSdsData`, `Sds::parseType4Data` | tetra-kit has explicit D-SDS and type-4 handling. Osmocom generic CMCE route here does not establish application decoding. |
| AI §28 SNDCP | `src/tetra_sndcp_pdu.c` type map and `src/tetra_mle.c` logging | `decoder/sndcp/sndcp.cc` / `Sndcp::service` emits RAW-DATA | Static partial coverage at these entry points. |
| EN 300 395-2 §§4–8 voice | `etsi_codec-patches/`; `src/lower_mac/tetra_lower_mac.c` traffic dump; external `sdecoder` | `recorder/audio/audio_decoder.cc` / `audio_decoder::process_frame` and C++ codec trees; `codec/` C files | Common ETSI algorithm/implementation lineage. Independent full voice conformance across both projects remains open. |

The comparison tool compiles the pinned lower-MAC functions against libosmocore `4a0db85e505e1b51f7307c0433ee4faaf7a932cd` and RapidJSON `297637bc0a0f00dc504dbc1a47ebdaa577f8ae19` respectively. It feeds exactly the four generated type-5 vectors without RF input. The C++ wrapper calls the existing Mac methods with constructor and original trellis configuration; access checking is disabled for the probe. Each probe is compared independently to the ETSI-derived expected type-1 and CRC result. Matching results demonstrate agreement for these vectors.

```bash
python -B -m research.reference.upstream.bsch_compare /path/osmo-tetra /path/tetra-kit /path/libosmocore /path/rapidjson
```

[Coverage matrix](DECODER_COVERAGE_MATRIX.md) · [Implementation gaps](IMPLEMENTATION_GAPS.md)
