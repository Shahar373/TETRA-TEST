"""Plaintext SDS application decoding for the reviewed subset."""
from research.reference.bitreader import BitReader, ParseError, bit_record

_ISO_8859 = {
    1: "latin-1", 2: "iso8859-2", 3: "iso8859-3", 4: "iso8859-4",
    5: "iso8859-5", 6: "iso8859-6", 7: "iso8859-7", 8: "iso8859-8",
    9: "iso8859-9", 10: "iso8859-10", 11: "iso8859-13",
    12: "iso8859-14", 13: "iso8859-15",
}


def simple_text(fields, base_offset=0):
    scheme = fields["text_coding_scheme"]["value"]
    text = fields["text"]
    raw = text["value"]
    if scheme not in _ISO_8859:
        return {"status": "unsupported_text_encoding", "text_coding_scheme": scheme, "raw": raw}
    if raw["bit_count"] % 8:
        raise ParseError("unaligned_text", base_offset + text["offset"], "8-bit text requires whole octets")
    try:
        decoded = bytes.fromhex(raw["hex"]).decode(_ISO_8859[scheme], errors="strict")
    except UnicodeDecodeError as error:
        raise ParseError("invalid_text", base_offset + text["offset"] + error.start * 8,
                         str(error)) from error
    return {"status": "decoded", "text_coding_scheme": scheme, "text": decoded, "raw": raw}


def classify_sds4(bits):
    reader = BitReader(bits)
    if reader.remaining < 8:
        return {"status": "missing_protocol_id", "raw": bit_record(bits)}
    identifier = reader.read_int(8)
    if identifier == 8:
        status = "opaque_e2ee"
    elif identifier in (2, 9):
        status = "simple_text"
    elif identifier >= 128:
        status = "unsupported_sds_tl"
    else:
        status = "unsupported_or_unknown_pid"
    return {"status": status, "protocol_id": identifier, "raw": bit_record(bits)}
