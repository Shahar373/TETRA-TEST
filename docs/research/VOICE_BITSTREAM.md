# Voice bitstream and reproduction

| Format | Representation | Validation |
|---|---|---|
| RF traffic burst | Matched TCH/S physical placement, steering and possible stealing | AI §§8–9 and MAC state; record boundaries explicitly |
| Type-4 TCH/S | 432 bits per ordinary two-frame slot | Annex B format stores them as 432 little-endian 16-bit 0/1 words |
| ETSI ANSI C channel file | 690 signed 16-bit words per channel record with synchronization and sample layout | Convert using the supplied converter. Compare the true 432-bit representation to Annex B. |
| ACELP serial | 138 16-bit 0/1 words per 30 ms, BFI followed by 137 speech bits | Validate representation and count BFI before invoking speech decoder. |
| PCM/WAV | 240 signed 16-bit samples per voice frame, 8 kHz mono | Report exact sample count and compare PCM bytes before creating WAV. |

For ordinary TCH/S two ACELP source frames make 60 ms of speech. Frame stealing changes which voice group can be recovered from a slot. Channel-code rearrangement and BW/speech time are independent from application encryption status.

Download the two pinned ZIP archives from the manifest to a local temporary directory. Python and a GCC-compatible C compiler build the externally acquired official codec in a scratch folder. The runner verifies ZIP hashes, uses fixed-width-compatible declarations and removes a DOS EOF marker from the official converter before compiling. It discards the build folder after use.

```bash
python -B -m research.cli voice-conformance /tmp/en_30039502v010303p0.zip /tmp/en_30039504v010301p0.zip
python -B -m research.cli voice-decode /tmp/en_30039502v010303p0.zip fixture.138 fixture.wav --protection plaintext_lab
```

The conformance command also supports `--wav` for locally authorised use. Software fixture results do not establish RF, codec homing, AMR, or equipment conformance.

[Results](VOICE_CODEC.md) · [Archive URLs and hashes](../../research/etsi/standards_manifest.json)
