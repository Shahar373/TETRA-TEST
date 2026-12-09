"""Bounded bit operations, strict JSON, and fixture loading."""

import hashlib
import json
import re
from functools import lru_cache
from importlib.resources import files
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

MAX_BITS = 262_144
MAX_JSON = 2_097_152


class InputError(ValueError):
    """Input violates the documented Phase 1 contract."""


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return (
        json.dumps(
            value,
            sort_keys=True,
            ensure_ascii=True,
            allow_nan=False,
            separators=(",", ":"),
        )
        + "\n"
    ).encode()


def strict_json(data):
    def object_from_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise InputError(f"duplicate JSON key {key!r}")
            result[key] = value
        return result

    def reject_constant(value):
        raise InputError(f"invalid JSON constant {value}")

    try:
        return json.loads(
            data, object_pairs_hook=object_from_pairs, parse_constant=reject_constant
        )
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise InputError(f"invalid JSON: {exc}") from exc


def read_limited(path, limit=MAX_JSON):
    with Path(path).open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise InputError(f"input exceeds {limit} bytes")
    return data


@lru_cache
def validator(name):
    schema = json.loads(
        files("tetra_test").joinpath(f"schemas/{name}.json").read_text()
    )
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def validate(name, value):
    try:
        validator(name).validate(value)
    except ValidationError as exc:
        location = ".".join(map(str, exc.absolute_path)) or "<root>"
        raise InputError(
            f"{name} {location}: {exc.validator} constraint failed"
        ) from exc
    return value


def require_bits(bits, *, limit=MAX_BITS):
    if not isinstance(bits, str) or len(bits) > limit or re.search(r"[^01]", bits):
        raise InputError(f"expected at most {limit} binary digits")
    return bits


def bit_value(bits, offset, length, significance="msb"):
    if offset < 0 or length < 1 or offset + length > len(bits):
        raise InputError(f"field [{offset}:{offset + length}] outside {len(bits)} bits")
    if significance not in {"msb", "lsb"}:
        raise InputError("field significance must be msb or lsb")
    part = require_bits(bits[offset : offset + length])
    return int(part if significance == "msb" else part[::-1], 2)


def ccitt(bits):
    """Non-reflected 0x1021 register with initial value 0xffff and no final XOR."""
    register = 0xFFFF
    for bit in require_bits(bits):
        feedback = (register >> 15) ^ int(bit)
        register = (register << 1) & 0xFFFF
        if feedback:
            register ^= 0x1021
    return register


def load_fixture(path):
    raw = read_limited(path)
    fixture = validate("fixture", strict_json(raw))
    bits = require_bits(fixture["bits"])
    if len(bits) != fixture["bit_length"]:
        raise InputError("declared bit length differs from the binary representation")
    if sha256(bits.encode("ascii")) != fixture["bits_sha256"]:
        raise InputError("fixture binary representation does not match bits_sha256")
    if fixture["format"] == "dl-continuous-type5" and len(bits) < 510:
        raise InputError("downlink input requires at least one 510-bit burst")
    expected = fixture.get("expected_bits")
    if expected is not None and fixture["format"] == "dl-continuous-type5":
        if len(expected) != 124 or not expected.startswith("1000"):
            raise InputError("expected downlink result must be one 124-bit SYSINFO PDU")
    if (
        expected is not None
        and fixture["format"] == "mac-type2-crc"
        and len(expected) not in {124, 140}
    ):
        raise InputError("expected Type 2 result must contain 124 or 140 bits")
    if expected is not None and fixture["scope"] == "opaque":
        raise InputError("opaque inputs have no expected plaintext")
    expected_sysinfo = fixture.get("expected_sysinfo")
    expected_sync = fixture.get("expected_sync")
    expected_sch_f = fixture.get("expected_sch_f")
    for label, inventory in (("SYNC", expected_sync), ("SCH/F", expected_sch_f)):
        if inventory is None:
            continue
        if fixture["format"] != "dl-continuous-type5" or fixture["scope"] == "opaque":
            raise InputError(f"expected {label} blocks require a clear Type 5 fixture")
        offsets = [item["burst_start_bit"] for item in inventory]
        if offsets[-1] + 510 > len(bits) or any(
            later < earlier + 510 for earlier, later in zip(offsets, offsets[1:])
        ):
            raise InputError(
                f"expected {label} burst coordinates must be ordered, nonoverlapping and complete"
            )
    if expected_sync is not None and expected_sch_f is not None:
        combined = sorted(
            item["burst_start_bit"] for item in (*expected_sync, *expected_sch_f)
        )
        if any(later < earlier + 510 for earlier, later in zip(combined, combined[1:])):
            raise InputError("SYNC and SCH/F burst expectations overlap")
    if expected_sysinfo == [] and expected_sync is None:
        raise InputError(
            "an empty SYSINFO expectation requires expected SYNC block evidence"
        )
    if expected_sysinfo is not None:
        if (
            expected is not None
            or fixture["format"] != "dl-continuous-type5"
            or fixture["scope"] == "opaque"
        ):
            raise InputError(
                "coordinate-aware SYSINFO expectations require a clear Type 5 fixture and replace expected_bits"
            )
        offsets = [item["burst_start_bit"] for item in expected_sysinfo]
        if offsets != sorted(set(offsets)) or any(
            offset + 510 > len(bits) for offset in offsets
        ):
            raise InputError(
                "expected SYSINFO coordinates must be unique, ordered and within complete bursts"
            )
    return fixture, sha256(raw)
