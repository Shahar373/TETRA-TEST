# Offline reference integration

## Channel and protocol scopes

| Boundary | Implemented evidence |
| --- | --- |
| Continuous downlink SYNC, BSCH | Extracts 120 Type 5 hard bits from the approved fixture using the observed physical coordinate. Track B's independent hard-decision code compares CRC and the 60 Type 1 bits with each reporting decoder. A trellis tie is recorded separately. |
| SYNC and D-MLE-SYNC | Applies the versioned Track B field layouts to accepted BSCH. The nested 29-bit MLE payload begins at parent bit 31. Protocol validation stays separate from CRC. |
| Continuous normal downlink, SCH/F | Compares accepted and rejected full-slot control block CRCs. The input is 432 bits in two spans, starting at burst-relative bits 14 and 282. The fixture uses a null MAC address and carries no user data. |
| Framed clear BL-UDATA | The standalone `llc-pdu` input parses the BL-UDATA discriminator and preserves the TL-SDU as an uninterpreted bit string. This path is exercised by a separate fixture with a supplied LLC boundary. |

The normal-burst trace does not infer an LLC boundary, traffic channel,
or protected payload. Opaque fixtures emit metadata only. The normal
SCH/F evidence comes from the two upstream decoders. The independent
channel implementation in this branch covers BSCH.

[ETSI air interface V2.3.2 §9.4.4.2.5 and §9.4.4.2.6](https://www.etsi.org/deliver/etsi_en/300300_300399/30039202/02.03.02_60/en_30039202v020302p.pdf#page=84) ·
[Track B source and V3.8.1 layouts](https://github.com/Shahar373/TETRA-TEST/tree/840cd5169fd837a2eca0d92ee744d1e8b00ac269/research/reference)

## Reproducible execution

```sh
tools/build-upstreams
tetra-test compare tests/vectors/downlink-multi-sysinfo.json --out runs/bsch
tetra-test compare tests/vectors/downlink-sch-f.json --out runs/sch-f
tetra-test replay tests/vectors/llc-bl-udata.json --out runs/llc
tetra-test report runs/bsch
```

Rebuild the pinned decoder copies when switching to this branch. The updated
patch attestations cover both SYNC and normal SCH/F trace markers. The
`bsch.jsonl` export records source offsets, Track B revision, hard-decision
path distance, separate CRC and interpretation states, and peer comparisons.
Its SHA-256 and aggregate verdict are in `summary.json`. The report
verifies the sidecar. Failed independent BSCH decodes expose neither
candidate Type 1 bits nor a parsed SYNC record.

On `downlink-multi-sysinfo`, there were five reference BSCH coordinates
and nine exact Type 1 agreements with upstream observations. On the
negative fixture, the two upstream decoders and the reference rejected
the corrupt BSCH. The normal fixture produced the expected pass at SYNC
stream offset 1530 and fail at 2040. Both upstream decoders observed each
normal block. The clear LLC fixture produced the expected five-bit TL-SDU.

## Speech software verification

`tools/verify-etsi-voice` runs the original Track B harness from its
pinned Git revision. Provide the official EN 300 395-2 V1.3.3 C-CODE
archive and EN 300 395-4 V1.3.1 Annex B/C vectors as local ZIP inputs.
The harness verifies their full SHA-256 hashes. It builds and runs from
temporary copies and emits metrics and hashes. The source archives and
test audio are external to this repository.

```sh
git fetch origin research/etsi-bitstream
tools/verify-etsi-voice /path/to/en_30039502v010303p0.zip /path/to/en_30039504v010301p0.zip
```

All five offline Annex B/C comparisons matched byte for byte. The run
produced 5,340 speech frames and 1,281,600 PCM samples at 8 kHz
(160.2 seconds), with zero BFI bad frames. The separate standalone
homing diagnostic produced 1,920 bytes compared with 2,528 bytes in
the checked archive. Annex B Table B.1 specifies 2,400 bytes for that
reference member. In a second local diagnostic, one continuous decoder
process handled the homing sequence followed by the Annex B input. The
post-homing output had the expected length and differed from Annex C PCM.
Equipment homing and RF conformance require a separate lab run.

[Official codec ZIP](https://www.etsi.org/deliver/etsi_en/300300_300399/30039502/01.03.03_60/en_30039502v010303p0.zip) ·
[Official vectors ZIP](https://www.etsi.org/deliver/etsi_en/300300_300399/30039504/01.03.01_60/en_30039504v010301p0.zip) ·
[ETSI conformance procedure and Annex B](https://www.etsi.org/deliver/etsi_en/300300_300399/30039504/01.03.01_60/en_30039504v010301p.pdf#page=17)

## Equipment checkpoint

Hosted Ubuntu x86-64 and ARM64 jobs run the same decoded-bit, CRC and
schema assertions. Actual WSL2 and Raspberry Pi 5 deployment, RSP1B
capture, and the IQ-to-Type-5 path remain separate checks. A reproducible
lab run needs an approved clear recording with sample rate, center
frequency, sample format, and an indication of the expected laboratory
signal. An existing authorized offline Type 5 capture can verify the
decoder path independently of demodulation.
