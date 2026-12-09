"""Validate and execute sequential, conditional field layouts."""
from itertools import product
import json
from pathlib import Path

from research.reference.bitreader import ParseError, bit_record

REGISTRY_PATH = Path(__file__).resolve().parents[2] / "protocol/registry/etsi_v1.json"
_FIELD_KEYS = {"id", "name", "type", "width", "offset", "order", "present_if", "status",
               "enum", "reserved", "range", "const", "clause"}


def load_registry(path=REGISTRY_PATH):
    registry = json.loads(Path(path).read_text(encoding="utf-8"))
    validate_registry(registry)
    return registry


def _presence(field, values):
    condition = field["present_if"]
    return condition is None or values.get(condition["field"]) in condition["in"]


def _domain(field, *, reserved=True):
    width = field["width"]
    bound = 1 << (width - 1)
    minimum, maximum = (-bound, bound - 1) if field["type"] == "int" else (0, 2 * bound - 1)
    low, high = field["range"] or (minimum, maximum)
    if not minimum <= low <= high <= maximum:
        raise ValueError(f'{field["id"]}: invalid numeric range')
    const = field["const"]
    if const is not None and not low <= const <= high:
        raise ValueError(f'{field["id"]}: constant outside range')
    legal = range(low, high + 1) if const is None else range(const, const + 1)
    return legal if reserved else [value for value in legal if not _reserved(field, value)]


def _reserved(field, value):
    return value in field["reserved"] or any(lo <= value <= hi
                                             for lo, hi in field.get("reserved_ranges", ()))


def validate_registry(registry):
    if registry["schema_version"] != 1 or not registry["pdus"]:
        raise ValueError("expected nonempty schema version 1 registry")
    pdu_ids = set()
    for pdu in registry["pdus"]:
        if pdu["id"] in pdu_ids or not pdu["fields"]:
            raise ValueError(f'{pdu["id"]}: duplicate or empty PDU')
        pdu_ids.add(pdu["id"])
        if not all(pdu[key] for key in ("id", "layer", "specification", "clause", "table", "profile", "directions", "release_reference")):
            raise ValueError(f'{pdu["id"]}: missing provenance or applicability')
        if not set(pdu["directions"]) <= {"uplink", "downlink"}:
            raise ValueError("invalid directions")
        fields, selectors = {}, {}
        for field in pdu["fields"]:
            if not _FIELD_KEYS <= set(field) <= _FIELD_KEYS | {"reserved_ranges"}:
                raise ValueError("unexpected or missing field properties")
            name, kind, width, offset = (field[key] for key in ("id", "type", "width", "offset"))
            if name in fields or not name or not field["name"] or not field["clause"]:
                raise ValueError("duplicate or undocumented field")
            if kind not in ("uint", "int", "bool", "enum", "bits") or field["order"] not in ("msb", "lsb"):
                raise ValueError(f"{name}: unknown type or ordering")
            if (offset != "cursor" and (type(offset) is not int or offset < 0)
                    or (field["order"] == "lsb" and kind in ("bits", "bool"))):
                raise ValueError(f"{name}: invalid offset or ordering")
            if type(width) is int:
                if not 1 <= width <= (4096 if kind == "bits" else 32) or (kind == "bool" and width != 1):
                    raise ValueError(f"{name}: impossible width")
                if kind != "bits":
                    legal = _domain(field)
                    bound = 1 << (width - 1)
                    physical = range(-bound, bound) if kind == "int" else range(2 * bound)
                    if (any(int(k) not in physical or _reserved(field, int(k)) for k in field["enum"])
                            or any(k not in physical for k in field["reserved"])
                            or any(lo not in physical or hi not in physical or lo > hi
                                   for lo, hi in field.get("reserved_ranges", ()))
                            or (field["const"] is not None and _reserved(field, field["const"]))
                            or len(legal) == sum(k in legal for k in set(field["reserved"]))):
                        raise ValueError(f"{name}: invalid enum, reserved or constant value")
            elif isinstance(width, dict):
                source = fields.get(width.get("from"))
                if (kind != "bits" or not source or source["type"] != "uint"
                        or source["present_if"] not in (None, field["present_if"])
                        or type(width.get("max")) is not int
                        or not _domain(source)[-1] <= width["max"] <= 4096):
                    raise ValueError(f"{name}: invalid length reference")
            elif width != "remaining" or kind != "bits":
                raise ValueError(f"{name}: invalid width")
            cond = field["present_if"]
            if cond:
                source = fields.get(cond["field"])
                if (not source or source["present_if"] or source["type"] not in ("uint", "enum", "bool")
                        or source["width"] > 8 or not cond["in"] or
                        not set(cond["in"]) <= set(_domain(source, reserved=False))):
                    raise ValueError(f"{name}: invalid presence condition")
                selectors[cond["field"]] = _domain(source, reserved=False)
            if field["status"] not in (("optional", "conditional") if cond else ("mandatory",)):
                raise ValueError(f"{name}: status disagrees with presence")
            fields[name] = field
        exact = pdu["exact_bits"]
        if exact is not None and (type(exact) is not int or exact < 1):
            raise ValueError(f'{pdu["id"]}: invalid exact bit count')
        for selection in product(*selectors.values()):
            values = dict(zip(selectors, selection))
            minimum = maximum = 0
            for field in fields.values():
                if not _presence(field, values):
                    continue
                width, offset = field["width"], field["offset"]
                if maximum is None or (offset != "cursor" and not minimum == maximum == offset):
                    raise ValueError(f'{field["id"]}: overlapping, gapped or ambiguous layout')
                if width == "remaining":
                    maximum = None
                elif isinstance(width, dict):
                    domain = _domain(fields[width["from"]])
                    minimum += domain[0]
                    maximum += domain[-1]
                else:
                    minimum += width
                    maximum += width
            if exact is not None and not minimum == maximum == exact:
                raise ValueError(f'{pdu["id"]}: exact count disagrees with layout')
    return len(pdu_ids)


def parse_layout(pdu, reader):
    start = reader.offset
    exact = pdu["exact_bits"]
    if exact is not None and reader.remaining != exact:
        raise ParseError("wrong_pdu_size", start, f"{pdu['id']} requires {exact} bits",
                         requested=exact, available=reader.remaining)
    raw_values, output = {}, []
    for field in pdu["fields"]:
        if not _presence(field, raw_values):
            continue
        width = field["width"]
        if isinstance(width, dict):
            width = raw_values[width["from"]]
        elif width == "remaining":
            width = reader.remaining
        offset = reader.offset
        kind = field["type"]
        if kind == "bits":
            value = bit_record(reader.read_bits(width))
        else:
            number = reader.read_int(width, signed=kind == "int", order=field["order"])
            if number not in _domain(field) or _reserved(field, number):
                raise ParseError("invalid_field", offset, f"{field['id']} has invalid value {number}")
            raw_values[field["id"]] = number
            value = number
            if kind == "enum":
                value = {"value": number, "name": field["enum"].get(str(number))}
            elif kind == "bool":
                value = bool(number)
        output.append({"id": field["id"], "offset": offset, "width": width, "value": value,
                       "clause": field["clause"]})
    return {"pdu": pdu["id"], "layer": pdu["layer"], "specification": pdu["specification"],
            "clause": pdu["clause"], "fields": output, "unknown_tail": reader.read_remaining()}
