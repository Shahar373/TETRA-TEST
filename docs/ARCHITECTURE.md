# Architecture

```mermaid
flowchart TD
  F["Fixture manifest"] --> V["Schema and hash validation"]
  V --> O["osmo-tetra subprocess"]
  V --> T["tetra-kit subprocess"]
  V --> P["Independent MAC interpreter"]
  O --> N["Normalized observations"]
  T --> N
  N --> P
  N --> D["Differential comparison"]
  P --> E["JSONL and run summary"]
  D --> E
```

The Python package owns contracts, replay and reports. Only
`adapters/offline.py` knows upstream commands and text formats. It
captures bounded diagnostic files and preserves the relevant source
lines. The adapters use the same Type 5 bytes. They emit one
observation per supported CRC-accepted SYSINFO occurrence. The native
C11 CRC library is a separately compiled reference check, with an
independent CTest vector. Python provides the installed CLI and a
bit-length-aware CRC check for arbitrary 124-bit MAC payloads.

## Data and trust boundaries

- `dl-continuous-type5` represents a stream of demodulated downlink
  bits. JSON stores binary digits. The adapter writes one numeric byte
  per bit to its temporary input file.
- `mac-type1` is a clear, framed MAC PDU. `mac-type2-crc` in this
  schema is a 124-bit MAC PDU plus its 16-bit outer block CRC without the
  four terminating convolutional-code tail bits. The inspector can
  render either. Raw bits keep air order. The display option changes
  significance within an annotated field, with offsets held fixed.
- `synthetic` and `lab-plaintext` are fixture author assertions.
  Review and approve plaintext before use. `opaque` fixtures
  enter neither analyzer nor decoder. Their reports contain identity,
  size, hash, and the skipped state.
- `null` means unavailable in version 1 records. The observed count,
  literal numerical zero, and raw reserved bit values retain their
  ordinary meaning. Independent CRC verification requires the residue
  from the full CRC-bearing input. Upstream output records retain the
  decoder's CRC evidence without claiming that this application checked it.
- Decoders use a temporary working directory, no inherited stdin,
  an execution timeout, and Linux file-size and core-dump limits.
  Some upstream socket initialization occurs even with file input.
  Use an isolated runner for laboratory files. The integration tests
  can be run inside an empty network namespace. The Linux adapters
  take no encryption options or key input.

## Reproducibility and comparison

`summary.json` is written last and acts as the completed-directory
marker. It contains application Git revision and dirty status when
discoverable, pinned upstream revisions, binary SHA-256s, software
versions, fixture and bit hashes, configuration, verdict, and log
hashes. Wheel installs can report a null source revision. Logs are
normalized for local socket numbers and file descriptors. JSONL and
summary are canonicalized for byte-stable export. Repeat runs may use
different output directories with the same experiment identifier.

Phase 1 aligns the supported SYSINFO occurrences in decoder order when
their counts agree. A count mismatch is incomplete without guessed
pairings. Agreement compares canonical stage bits and their semantics.
A compatible but distinct representation can be recorded without
overriding the canonical comparison. An independently expected value
is needed for a passing run verdict. A candidate defect is a triage
result. Specification ambiguity needs a cited, reviewed interpretation.
Phase 1 does not resolve ambiguous clauses automatically.

The independent parser starts with EN 300 392-2 V2.3.2 §21.4.4 and
§18.4.2.2. Its initial implementation interprets the SYSINFO broadcast
variant, marks option contents and service flag subfields as partial,
and retains unknown or reserved material. The security model uses the
class table from TS 100 392-7 V4.1.1 with abstract Set A key types.
Versioning the definitions separately allows analysis against a newer
edition to preserve the semantics of old fixtures.

[Air Interface](https://www.etsi.org/deliver/etsi_en/300300_300399/30039202/02.03.02_60/en_30039202v020302p.pdf) ·
[Security TS](https://www.etsi.org/deliver/etsi_ts/100300_100399/10039207/04.01.01_60/ts_10039207v040101p.pdf)
