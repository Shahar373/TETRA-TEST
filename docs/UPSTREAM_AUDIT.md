# Upstream audit

The audit used the default-branch snapshots listed below on 2026-12-09.
Both pins are Git submodule gitlinks. The executable checks ran the exact
pinned sources from separate build directories. The decoder integration
exercises the downlink SYSINFO path. Source-only findings are identified below.

| Project | Snapshot | Structure | Build and dependencies |
| --- | --- | --- | --- |
| osmo-tetra | `59fb603999ca1c0302366e07253fd65b2d1fe7ca`, 2025-12-16 | `src/phy`, `src/lower_mac`, MAC and higher protocol files in `src`, `src/demod`, `src/crypto`, `etsi_codec-patches`, `contrib` | Native C with GNU Make, GCC and libosmocore. `tetra-rx` calls talloc directly. The build wrapper links talloc explicitly. GNU Radio scripts and external ETSI codec are optional for upstream and unnecessary for Phase 1. |
| tetra-kit | `7306a08c2dc753de636aaea8187e6ac5a3a99d02`, 2024-03-03 | `phy`, `decoder`, `recorder`, `codec`. `decoder` has MAC, LLC, MLE, MM, CMCE, SNDCP, U-plane, common utilities and wire reporting. The root `.gitmodules` has no entries. | GNU Make, G++ with C++11, RapidJSON headers, zlib and POSIX socket APIs. `build.sh` also builds the separate recorder and codec. GNU Radio is needed only for upstream demodulation. |

The osmo-tetra GitHub repository mirrors the primary project at Osmocom.
The latest mirror commit at audit contains a cryptography change. The
tetra-kit default branch tip is a 2024 merge. These dates describe the
pins and do not establish vendor support or abandonment. [osmo-tetra pin](https://github.com/osmocom/osmo-tetra/tree/59fb603999ca1c0302366e07253fd65b2d1fe7ca) · [tetra-kit pin](https://github.com/sct-wavelab/tetra-kit/tree/7306a08c2dc753de636aaea8187e6ac5a3a99d02)

## osmo-tetra

- `src/tetra-rx.c` takes a hard-bit file with a byte per binary digit
  value. It feeds chunks to `phy/tetra_burst_sync.c` and initializes a
  localhost GSMTAP socket. Adjacent source tools cover float conversion
  and GNU Radio demodulation. Phase 1 uses the file path directly.
- `phy/tetra_burst_sync.c` acquires continuous downlink training and
  handles synchronization and normal bursts. `lower_mac/tetra_lower_mac.c`
  implements descrambling, deinterleaving, depuncturing, Viterbi decoding,
  and CRC checks on selected logical blocks, and exposes CRC-accepted
  Type 1 bits on stdout. Its Type 2–5 debug statements depend on build
  settings. The AACH path contains a Reed–Muller decode TODO. The
  phase-1 adapter uses the CRC-protected SB2 path.
- `tetra_upper_mac.c`, `tetra_llc.c`, `tetra_mle.c` and the
  `*_pdu.c` files handle selected MAC, LLC, MLE, mobility, circuit-mode,
  and data messages. GSMTAP, diagnostic output, and optional traffic
  dumps are available upstream. Several paths are partial, including
  TODOs in `TODO`, MAC fragment handling, and unresolved uplink receive
  coverage. Uplink frequency calculation and channel labels are present.
  The audited `tetra-rx` entry point is a downlink receiver.
- `src/Makefile` builds `crc_test` and `conv_enc_test`. Both passed
  locally, with zero CRC errors reported by `conv_enc_test`. The latter
  seeds portions of its round-trip tests from wall-clock time. The
  optional `tetra-rx-tests.sh` is a timing harness requiring a caller
  corpus and includes a `bc` dependency for comparisons.

## tetra-kit

- `decoder/main.cc` provides local UDP input, `-i` file replay,
  one byte per hard bit by default, and `-P` packed octets. The
  outbound reports normally use UDP JSON. `-w` enables experimental
  Wireshark output, and the recorder processes reporting data
  separately. Only the unpacked file path was executed in Phase 1.
- `decoder/decoder.cc` matches downlink boundary and training patterns.
  `decoder/mac/mac.cc` handles synchronization and normal downlink
  bursts, with independent descrambling, Viterbi and CRC logic.
  Source shows Reed–Muller decoding for AACH and a CRC gate on
  both BSCH and SCH/HD. At debug level 3, stdout includes burst
  data, upper-MAC payloads, and the 124-bit SYSINFO argument.
- `decoder/{llc,mle,mm,cmce,sndcp,uplane}` contain separate protocol
  handlers. README lists segmentation/reassembly and SDS limitations.
  `pduProcessSysinfo` calculates downlink frequency and leaves uplink
  frequency at zero internally. Phase 1 exports tetra-kit uplink
  frequency as unavailable. The investigated receiver is downlink;
  a supported DMO or uplink receive entry point was not found.
- `decoder/Makefile` has a `test` target but its `test.o` has no
  source in the pin. Running the target failed at that missing
  prerequisite. Phase 1 ran the actual decoder on both committed
  synthetic fixtures and verified the emitted Type 1 bits.

## Runtime evidence

The two synthetic downlink inputs each contain one clean target SYSINFO
plus acquisition traffic. Both decoders exited successfully, produced
one 124-bit normalized payload per input, and matched the independently
assembled Type 1 fixture bit for bit. No RF devices were attached.
Detailed test counts and remaining coverage are in [HANDOFF.md](HANDOFF.md).
