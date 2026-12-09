# Golden vectors and commands

The [manifest](../../research/vectors/manifest.json) separates independently derived vectors, official external fixtures and upstream regressions. Each synthetic fixture describes its input, expected result, edition, clause and generation method. Expected values derive from original input field literals or a separate forward encoder. The upstream probes are linked to these expectations as observations. They supply no expected values.

```bash
python -B research/vectors/generate.py --check
python -B -m unittest discover -s research/tests -v
python -B -m research.cli inspect 2a80 --encoding hex --bits 9
python -B -m research.cli vectors
python -B -m research.cli registry
python -B -m research.cli coverage
```

Binary text is in stream order. Hex uses MSB-first octet packing by default and accepts odd nibbles. For raw files use `@path --encoding file-bytes`. For text fixture files use `@path --encoding bin` or `--encoding hex`. Add `--bits` for padded input and `--offset` for a known boundary. Validators emit structured JSON; parse outputs include each field offset and retained raw bits. Use `data --format text` for supported applications, or `hex` and `bin` for original PDU bits.

The 36 independent fixtures cover ordering/offsets, field extraction, length errors, CRC pass and fail, hard error correction, conditional elements, voice serial and BFI shape, plaintext SDS, one SNDCP envelope and protected metadata. `voice-conformance` exercises the official external vectors. It reports real measurements in a separate invocation. The upstream-regression bucket is empty until a fixture independently pinpoints a reproducible upstream-specific regression.

[Voice commands](VOICE_BITSTREAM.md) · [Upstream probe](ETSI_TO_SOURCE_MAP.md)
