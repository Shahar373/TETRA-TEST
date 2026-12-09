"""Independent downlink MAC broadcast interpretation."""

from dataclasses import dataclass

from .core import bit_value, ccitt, require_bits

AI = "ETSI EN 300 392-2 V2.3.2"
BROADCAST_SPEC = f"{AI} 21.4.4 table 332"
SYSINFO_SPEC = f"{AI} 21.4.4.1 table 333"
MLE_SPEC = f"{AI} 18.4.2.2"


@dataclass(frozen=True)
class Field:
    name: str
    offset: int
    length: int
    spec: str = SYSINFO_SPEC
    state: str = "decoded"


BROADCAST = (
    Field("pdu_type", 0, 2, BROADCAST_SPEC),
    Field("broadcast_type", 2, 2, BROADCAST_SPEC),
)
SYSINFO = BROADCAST + (
    Field("main_carrier", 4, 12),
    Field("frequency_band", 16, 4),
    Field("offset_code", 20, 2),
    Field("duplex_spacing_code", 22, 3),
    Field("reverse_operation", 25, 1),
    Field("common_secondary_channels", 26, 2),
    Field("max_tx_power_code", 28, 3),
    Field("minimum_access_level_code", 31, 4),
    Field("access_parameter_code", 35, 4),
    Field("downlink_timeout_code", 39, 4),
    Field("hyperframe_or_key_flag", 43, 1),
    Field("hyperframe_or_key_value", 44, 16),
    Field("option_selector", 60, 2),
    Field("option_contents", 62, 20, state="unsupported"),
    Field("location_area", 82, 14, MLE_SPEC),
    Field("subscriber_class", 96, 16, MLE_SPEC),
    Field("base_station_service_bits", 112, 12, MLE_SPEC, "raw"),
)


def parse_mac(bits, crc_status="unknown"):
    require_bits(bits)
    result = {
        "version": "mac-broadcast/1",
        "status": "incomplete",
        "message_type": None,
        "verified": False,
        "fields": {},
        "errors": [],
        "warnings": [],
        "references": [BROADCAST_SPEC],
        "uninterpreted_bits": bits,
    }
    if len(bits) < 2:
        result["errors"].append({"code": "truncated", "expected_min_bits": 2})
        return result

    pdu_type = bit_value(bits, 0, 2)
    definitions = BROADCAST[:1]
    if pdu_type == 2:
        definitions = BROADCAST
    if pdu_type == 2 and len(bits) >= 4:
        subtype = bit_value(bits, 2, 2)
        if subtype == 0:
            result["message_type"] = "SYSINFO"
            result["references"].extend((SYSINFO_SPEC, MLE_SPEC))
            definitions = SYSINFO
        elif subtype == 1:
            result["message_type"] = "ACCESS-DEFINE"

    covered = 0
    for field in definitions:
        if field.offset + field.length > len(bits):
            break
        covered = field.offset + field.length
        result["fields"][field.name] = {
            "offset": field.offset,
            "length": field.length,
            "spec": field.spec,
            "state": field.state,
            "value": bit_value(bits, field.offset, field.length),
        }
    result["uninterpreted_bits"] = bits[covered:]

    if covered < definitions[-1].offset + definitions[-1].length:
        result["errors"].append(
            {
                "code": "truncated",
                "expected_min_bits": definitions[-1].offset + definitions[-1].length,
            }
        )
    elif definitions is not SYSINFO:
        result["status"] = "unsupported"
        if pdu_type == 2 and result["message_type"] is None:
            result["warnings"].append("reserved_broadcast_type")
    elif len(bits) != 124:
        result["status"] = "malformed"
        result["errors"].append({"code": "unexpected_length", "expected_bits": 124})
    else:
        result["status"] = "parsed"
        fields = result["fields"]
        if fields["max_tx_power_code"]["value"] == 0:
            fields["max_tx_power_code"]["state"] = "reserved"
            result["warnings"].append("reserved_max_tx_power_code")
        fields["hyperframe_or_key_value"]["meaning"] = (
            "hyperframe"
            if fields["hyperframe_or_key_flag"]["value"] == 0
            else "CCK identifier or SCK version"
        )
        result["verified"] = crc_status == "pass" and not result["warnings"]

    if crc_status == "fail":
        result["warnings"].append("crc_failed")
    return result


def verify_mac_crc(bits):
    require_bits(bits)
    if len(bits) != 140:
        return "unknown"
    return "pass" if ccitt(bits) == 0x1D0F else "fail"
