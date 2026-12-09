# Synthetic IQ to Type 5 conformance

The offline fixture path synthesizes π/4-DQPSK complex baseband from a
committed synthetic Type 5 test vector. The receiver recovers Type 5
hard bits and runs the existing differential decoder, CRC and protocol
checks using the recovered bits. It compares them with the Type 5 golden
vector before reporting success.

The reference uses the bit order and phase mapping in ETSI EN 300 392-2
V3.8.1 §5.4, table 5.1, and the square-root raised-cosine model in §5.5
with roll-off 0.35. There are two bits per symbol at 18 ksymbols/s.
The pulse is a finite, unit-energy approximation. [ETSI EN 300 392-2 V3.8.1](https://www.etsi.org/deliver/etsi_en/300300_300399/30039202/03.08.01_60/en_30039202v030801p.pdf#page=73)

## Reproduce

```sh
python -m pip install -e '.[iq]'
tools/build-upstreams

tetra-test iq synthesize tests/vectors/downlink-multi-sysinfo.json \
  --frequency-offset-hz 900 --snr-db 20 --sample-offset 3 \
  --out runs/iq

tetra-test iq compare runs/iq --fixture tests/vectors/downlink-multi-sysinfo.json \
  --out runs/iq-check
tetra-test report runs/iq-check
```

`signal.cf32` stores little-endian float32 I/Q pairs. The adjacent
`iq.json` binds the exact sample SHA-256 and test fixture SHA-256,
the sample rate, the number of meaningful bits, and a one-symbol
search window for the first phase reference. It also records the
synthetic impairment settings. The receiver uses the search window,
sample rate and bit count to recover data. It estimates the actual
timing phase and the frequency offset from the signal, without
using the configured offset, configured timing delay or golden bits
in the symbol decisions.

The report records the recovered Type 5 SHA-256 in `bits_sha256`,
the original Type 5 golden SHA-256 in `iq_evidence`, and the count
and first offset of mismatched bits. `recovered-type5.txt` retains
the exact bit string delivered to the adapters. A Type 5 error
makes the IQ run fail even if the downstream channel decoder
recovers the expected payload.

## Verified scope

The main fixture has 2,784 Type 5 bits at 144 kS/s with a three-sample
delay, +900 Hz constant offset and seeded white complex noise at
20 dB nominal matched-symbol SNR. The recovery yielded zero Type 5
mismatches and estimated the offset at +899.81 Hz in the local run.
Both upstream decoders recovered both expected SYSINFO messages at
the original coordinates, and the independent BSCH reference matched
the upstream Type 1 results.

The component tests also exercise 72, 144 and 288 kS/s, both signs
of carrier offset, a deliberately corrupted BSCH Type 5 bit, and
rejection of low-coherence, silence, truncated or corrupted inputs.
The BSCH channel decoders agreed after correcting the injected bit,
while the IQ comparison retained the Type 5 mismatch and failed the run. SNR is
the seeded conformance setting, with noise normalized for a unit-energy
matched filter. It does not establish field sensitivity.

The path accepts only synthetic continuous downlink fixtures with
a declared first-reference window. It uses integer samples per
symbol, fixed sampling-clock cadence and a constant carrier offset.
Blind burst acquisition, sample-rate conversion, sampling-clock
drift, multipath equalization and SDR device validation are separate
steps. The existing archive with unknown source is outside this
verification.
