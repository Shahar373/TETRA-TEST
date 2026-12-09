"""Bounded interpretation of the fixed Track B broadcast and clear LLC layouts."""

import json
from importlib.resources import files

from .core import InputError, bit_value, require_bits

_REGISTRY = json.loads(files("tetra_test").joinpath("track_b_layouts.json").read_text())
TRACK_B_REVISION = _REGISTRY["revision"]
LAYOUTS = _REGISTRY["layouts"]


def interpret(name, bits, *, expected_version=1):
    require_bits(bits)
    layout = LAYOUTS.get(name)
    if layout is None or expected_version != _REGISTRY["schema_version"]:
        return {
            "status": "unsupported",
            "fields": {},
            "errors": ["unknown layout version"],
        }
    size = layout["exact_bits"]
    result = {
        "status": "parsed",
        "message_type": name,
        "fields": {},
        "errors": [],
        "reference": {key: layout[key] for key in ("specification", "clause", "table")},
    }
    if (size is not None and len(bits) != size) or (
        name == "BL-UDATA" and len(bits) < 4
    ):
        result["status"] = "malformed"
        result["errors"].append("unexpected bit length")
        return result

    for field in layout["fields"]:
        field_name, offset, width = field["id"], field["offset"], field["width"]
        if width == "remaining":
            width = len(bits) - offset
        if field["type"] == "bits":
            value = bits[offset : offset + width]
        else:
            value = bit_value(bits, offset, width)
        data = {"offset": offset, "length": width, "value": value}
        result["fields"][field_name] = data
        if name == "BL-UDATA" and field_name == "llc_type" and value != field["const"]:
            result["status"] = "unsupported"
            result["errors"].append("LLC discriminator outside the supported profile")
            return result
        if field_name == "system_code" and value > 3:
            result["status"] = "unsupported"
            result["errors"].append("system code outside the baseline profile")
            return result
        if ("const" in field and value != field["const"]) or (
            "range" in field and not field["range"][0] <= value <= field["range"][1]
        ):
            result["status"] = "malformed"
            result["errors"].append(f"invalid {field_name}")
        if "enum" in field:
            data["label"] = field["enum"].get(str(value))

    if name == "SYNC" and result["status"] == "parsed":
        fields = result["fields"]
        result["timeslot_number"] = fields["timeslot_index"]["value"] + 1
        result["ts_reserved_frames_applies"] = fields["sharing_mode"]["value"] == 2
        mle = interpret("D-MLE-SYNC", fields["mle_sdu"]["value"])
        result["mle"] = {**mle, "offset_in_parent": fields["mle_sdu"]["offset"]}
    return result


def interpret_clear_llc(bits, scope):
    """Accept only an explicitly clear, framed LLC PDU."""
    if scope == "opaque":
        return {"status": "opaque", "fields": {}, "errors": []}
    if scope not in {"synthetic", "lab-plaintext"}:
        raise InputError("unsupported LLC fixture scope")
    return interpret("BL-UDATA", bits)
