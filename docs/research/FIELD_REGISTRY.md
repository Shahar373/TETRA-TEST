# Field registry and bit reader

The [v1 registry](../../research/protocol/registry/etsi_v1.json) covers seven initial layouts and 44 fields. Each PDU declares the edition, table, direction and profile. Every field has its own identifier, type, order, width or length reference, offset rule, condition and clause. Mandatory fields with ignored semantics stay on the wire, for example SYNC reserved-frame bits outside MCCH sharing.

| Offset form | Meaning |
|---|---|
| Integer | Zero-based absolute position within the PDU. Recorded CLI offsets are relative to the input buffer. |
| cursor | Immediately follows the previous present field. |
| width.from | Read the length from a preceding unsigned field of the same layout and enforce its declared bound. |
| remaining | Consume exactly the remainder of the admitted PDU. |

The validator checks references, enum and reserved values, widths, duplicate IDs, and cursor ranges for each supported selector combination. The [schema](../../research/protocol/schema/registry-v1.json) defines exchange shape. The Python validator provides the layout checks. Unknown enum values have a numeric value and a null label. Values conclusively reserved under this profile produce structured field errors. The Annex E extension IDs and bodies are preserved in neutral form.

For hex `2a80` with explicit length 9, the packed stream is `001010101`. As a BL-UDATA fixture, offsets 0–3 contain discriminator `0010` and offsets 4–8 contain TL-SDU `10101`. Its hexadecimal representation is `a8` with a bit count of five; zero padding belongs to the display representation.

```bash
python -B -m research.cli parse 2a80 --encoding hex --bits 9 --pdu BL-UDATA --protection plaintext_lab
python -B -m research.cli registry
```

[Golden vectors](GOLDEN_VECTORS.md)
