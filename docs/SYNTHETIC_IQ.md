# Offline IQ to Type 5 conformance and laboratory replay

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

## Blind acquisition and sample-rate conversion

```sh
tetra-test iq synthesize tests/vectors/downlink-blind-multi.json \
  --blind --leading-symbols 383 --sample-rate-hz 250000 --out runs/blind-iq
tetra-test iq compare runs/blind-iq \
  --fixture tests/vectors/downlink-blind-multi.json --out runs/blind-iq-check
```

Blind captures omit the timing window. The receiver scans sample phases
for the 38-bit continuous downlink SYNC training sequence and checks
the burst boundary bits and independent BSCH CRC before choosing a start.
The expected bit count in synthetic manifests bounds the recovered window.
The golden bits are compared after demodulation. The SYNC layout is
specified in EN 300 392-2 V3.8.1 §9.4.4.2.6, table 9.9.
[ETSI EN 300 392-2 V3.8.1](https://www.etsi.org/deliver/etsi_en/300300_300399/30039202/03.08.01_60/en_30039202v030801p.pdf)

Native rates of 72, 144 and 288 kS/s keep their input rate. The blind
path converts other supported rates to 144 kS/s with a polyphase FIR.
It accepts original rates between 72 kS/s and 2.4 MS/s when both reduced
resampling factors are at most 2,000. Input and processing arrays are
limited to 2.4 million samples each. Evidence retains timing and rate in
both sample domains and the SciPy version when conversion runs.
[SciPy `resample_poly`](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.resample_poly.html)

The 250 kS/s fixture with 383 lead-in symbols produced 2,762 matching
Type 5 bits and two agreed SYSINFO payloads at offsets 1020 and 2040.
The independent BSCH reference checked five coordinates and matched nine
upstream Type 1 observations. Component cases cover blind recovery at
96, 144, 250 and 1,000 kS/s, lead-in up to 1,677 symbols, both signs of a
constant carrier offset, and rejection when training is present with a
failing BSCH CRC.

## Approved laboratory IQ

Provide a raw `cf32le` capture from an isolated, authorized lab that was
configured for plaintext continuous TMO downlink. The file contains
interleaved little-endian float32 I and Q with no header. Supply the exact
sample rate in samples per second from the acquisition setup. Capture the
signal centered at baseband with a stable sampling clock. Include a lead-in,
complete SYNC bursts and trailing samples for the matched filter.

```sh
tetra-test iq lab-replay /path/to/approved.capture.cf32 \
  --sample-rate-hz 250000 --approved-lab-plaintext \
  --fixture-id lab-case-001 --max-bursts 5 --out runs/lab-case-001
tetra-test report runs/lab-case-001 --json
```

Record the approved setup, capture device and firmware, expected broadcast
parameters and their independent source with the lab run. The CLI records
the raw IQ SHA-256, processed sample rate, start, recovered Type 5 manifest,
and decoder evidence. Keep the original and replay outputs in the lab's
approved storage. Git fixtures are synthetic only.

Without a golden Type 5 reference, the CLI reports agreement as observational
and returns `inconclusive` (exit 2). A detected disagreement can produce
`fail` (exit 1). Inspect `summary.json` or use `tetra-test report` to distinguish
a completed inconclusive run from input rejection. `--max-bursts` caps a
contiguous window of complete 510-bit slots after acquisition. Subsequent
slots may contain signal loss, other burst layouts or invalid blocks.

The lab command was exercised end-to-end with synthetic IQ, including
deterministic replays and refusal of malformed samples. Verification with an
actual approved SDR capture remains pending. The receiver currently assumes
fixed symbol cadence and constant carrier offset. Sampling-clock drift,
multipath equalization, burst reacquisition after signal loss, SDR drivers,
uplink and DMO are outside this receiver's verified scope.
