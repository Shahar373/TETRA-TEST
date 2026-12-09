"""Side-effect-free reference parser for explicitly plaintext fixtures."""
from research.reference.bitreader import BitReader, ParseError, bit_record
from research.reference.data import classify_sds4, simple_text

from .registry import load_registry, parse_layout

PROTECTION_STATES = ("plaintext_lab", "ciphertext", "unknown")
_PDU_REGISTRY = {pdu["id"]: pdu for pdu in load_registry()["pdus"]}


def _parse_optional(raw, base):
    reader = BitReader(raw)
    elements = []
    while reader.read_bool():
        offset = base + reader.offset
        identifier = reader.read_int(4)
        width = reader.read_int(11)
        if width == 0:
            raise ParseError("invalid_optional_length", offset + 4, "extension length zero is reserved")
        elements.append({"identifier": identifier, "offset": offset, "value": bit_record(reader.read_bits(width))})
    if not elements or reader.remaining:
        raise ParseError("invalid_optional_tail", reader.offset, "inconsistent optional-elements length or presence")
    return elements


def parse_pdu(name, reader, *, protection="unknown", direction="downlink"):
    if protection not in PROTECTION_STATES or direction not in ("downlink", "uplink"):
        raise ValueError("invalid protection state or direction")
    if name not in _PDU_REGISTRY:
        raise ValueError(f"unsupported PDU: {name}")
    base = reader.offset
    raw = bit_record(reader.bits[base:])
    record = {"pdu": name, "direction": direction, "protection": protection, "raw": raw}
    if protection != "plaintext_lab":
        return dict(record, validation="opaque", fields=[])
    pdu = _PDU_REGISTRY[name]
    if direction not in pdu["directions"]:
        raise ParseError("wrong_direction", base, f"{name} is not defined for {direction} in this profile")
    record.update(parse_layout(pdu, reader), validation="pass")
    fields = {field["id"]: field for field in record["fields"]}
    if "optional_elements_present" in fields:
        flag = fields["optional_elements_present"]
        offset = flag["offset"] + 1
        if flag["value"]:
            try:
                record["optional_elements"] = _parse_optional(record["unknown_tail"]["bits"], offset)
            except ParseError as error:
                if error.code == "truncated" or error.code == "invalid_optional_tail":
                    error.offset += offset
                raise
            record["validation"] = "partial"
        elif record["unknown_tail"]["bit_count"]:
            raise ParseError("unexpected_trailing_bits", offset, "optional-present flag is clear")
    if name == "SYNC":
        record["timeslot_number"] = fields["timeslot_index"]["value"] + 1
        record["ts_reserved_frames_applies"] = fields["sharing_mode"]["value"]["value"] == 2
        child = fields["mle_sdu"]
        record["mle"] = parse_pdu("D-MLE-SYNC", BitReader(child["value"]["bits"]), protection=protection)
        record["mle"]["offset_in_parent"] = child["offset"] - base
    elif name == "D-SDS-DATA" and "user_data_4" in fields:
        child = fields["user_data_4"]
        bits = child["value"]["bits"]
        data = classify_sds4(bits)
        if data["status"] == "simple_text":
            try:
                data = dict(data, parsed=parse_pdu("SDS-SIMPLE-TEXT", BitReader(bits), protection=protection))
                data["status"] = data["parsed"]["application"]["status"]
            except ParseError as error:
                error.offset += child["offset"]
                raise
        if data["status"] != "decoded":
            record["validation"] = "partial"
        record["application"] = data
    elif name == "SDS-SIMPLE-TEXT":
        if fields["protocol_id"]["value"]["name"] is None:
            raise ParseError("wrong_protocol_id", base, "expected PID 2 or PID 9")
        record["application"] = simple_text(fields)
        if record["application"]["status"] != "decoded":
            record["validation"] = "partial"
    elif name == "SN-UNITDATA":
        compressed = any(fields[key]["value"] != 0 for key in ("pcomp", "dcomp"))
        record["network_payload"] = {"status": "opaque_compressed" if compressed else "opaque_network_pdu",
                                     "raw": fields["n_pdu"]["value"]}
        record["validation"] = "partial"
    return record
