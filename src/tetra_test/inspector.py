"""Binary and hexadecimal presentation with explicit field significance."""

from .core import InputError, bit_value, require_bits
from .protocol import parse_mac, verify_mac_crc
from .track_b import interpret_clear_llc


def presentation(bits):
    zeros = (-len(bits)) % 4
    digits = "".join(
        f"{int(part, 2):x}"
        for part in (
            bits[index : index + 4].ljust(4, "0") for index in range(0, len(bits), 4)
        )
    )
    return {
        "binary": bits,
        "hex": digits,
        "bit_length": len(bits),
        "hex_right_zero_padding_bits": zeros,
    }


def inspect(fixture, significance="msb"):
    fmt = fixture["format"]
    bits = fixture["bits"]
    if fmt == "dl-continuous-type5":
        raise InputError(
            "replay the Type 5 fixture first; inspect accepts MAC and clear LLC PDU fixtures"
        )
    if fixture["scope"] == "opaque":
        return {"format": fmt, "status": "opaque", "bit_length": len(bits)}
    expected = fixture.get("expected_bits")
    if expected is not None:
        require_bits(expected)
    crc = "unknown"
    pdu_bits = bits
    if fmt == "mac-type2-crc":
        crc = verify_mac_crc(bits)
        if len(bits) != 140:
            return {
                "format": fmt,
                "crc_status": crc,
                "status": "malformed",
                "error": {"code": "unexpected_length", "expected_bits": 140},
                **presentation(bits),
            }
        pdu_bits = bits[:124]
    parsed = (
        interpret_clear_llc(pdu_bits, fixture["scope"])
        if fmt == "llc-pdu"
        else parse_mac(pdu_bits, crc)
    )
    compared = (
        pdu_bits
        if fmt == "mac-type2-crc" and expected is not None and len(expected) == 124
        else bits
    )
    annotations = []
    for name, field in parsed["fields"].items():
        offset, length = field["offset"], field["length"]
        annotation = {
            "name": name,
            **field,
            "binary": bits[offset : offset + length],
            "display_value": bit_value(bits, offset, length, significance)
            if isinstance(field["value"], int)
            else field["value"],
        }
        if expected is not None:
            part = expected[offset : offset + length]
            annotation["expected"] = (
                (
                    bit_value(expected, offset, length, significance)
                    if isinstance(field["value"], int)
                    else part
                )
                if len(part) == length
                else None
            )
            annotation["differs"] = annotation["binary"] != part
        annotations.append(annotation)
    if fmt == "mac-type2-crc":
        annotations.append(
            {
                "name": "crc",
                "offset": 124,
                "length": 16,
                "spec": "ETSI EN 300 392-2 V2.3.2 8.2.3 and 8.3",
                "state": crc,
                "value": bit_value(bits, 124, 16),
                "binary": bits[124:],
                "display_value": bit_value(bits, 124, 16, significance),
                "expected": bit_value(expected, 124, 16, significance)
                if expected is not None and len(expected) == 140
                else None,
                "differs": bits[124:] != expected[124:]
                if expected is not None and len(expected) == 140
                else None,
            }
        )
    return {
        "format": fmt,
        "status": parsed["status"],
        "field_significance": significance,
        "offset_convention": "zero-based in input order",
        "crc_status": crc,
        **presentation(bits),
        "annotations": annotations,
        "expected": presentation(expected) if expected is not None else None,
        "differing_bit_offsets": [
            i
            for i in range(max(len(compared), len(expected)))
            if compared[i : i + 1] != expected[i : i + 1]
        ]
        if expected is not None
        else None,
        "parser": parsed,
    }
