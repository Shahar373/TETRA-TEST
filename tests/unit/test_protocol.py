import binascii

import pytest

from tetra_test.core import InputError, bit_value, ccitt, load_fixture
from tetra_test.inspector import inspect
from tetra_test.protocol import parse_mac, verify_mac_crc


@pytest.mark.parametrize(
    ("name", "carrier", "band", "offset", "area"),
    [
        ("baseline", 400, 4, 0, 0),
        ("offset", 801, 4, 2, 12),
    ],
)
def test_golden_fields(vectors, name, carrier, band, offset, area):
    fixture, _ = load_fixture(vectors / f"sysinfo-{name}.json")
    result = inspect(fixture)
    parsed = result["parser"]
    fields = parsed["fields"]
    assert parsed["verified"]
    assert result["crc_status"] == "pass"
    assert result["differing_bit_offsets"] == []
    assert parsed["message_type"] == "SYSINFO"
    assert (
        fields["main_carrier"]["value"],
        fields["frequency_band"]["value"],
        fields["offset_code"]["value"],
        fields["location_area"]["value"],
    ) == (carrier, band, offset, area)
    assert fields["subscriber_class"]["value"] == 65535
    assert fields["hyperframe_or_key_value"]["value"] == 2
    assert fields["main_carrier"]["offset"] == 4
    assert fields["main_carrier"]["length"] == 12
    assert fields["option_contents"]["state"] == "unsupported"
    assert result["annotations"][-1]["offset"] == 124
    assert len(result["hex"]) == 35


def test_independent_byte_aligned_crc():
    expected = binascii.crc_hqx(b"123456789", 0xFFFF)
    bits = "".join(f"{byte:08b}" for byte in b"123456789")
    assert expected == 0x29B1
    assert ccitt(bits) == expected
    assert ccitt(bits + f"{expected ^ 0xFFFF:016b}") == 0x1D0F


def test_crc_corruption_and_expected_differences(vectors):
    fixture, _ = load_fixture(vectors / "sysinfo-baseline.json")
    offset = 15
    bits = fixture["bits"]
    actual = bits[:offset] + ("0" if bits[offset] == "1" else "1") + bits[offset + 1 :]
    result = inspect({**fixture, "bits": actual})
    assert result["differing_bit_offsets"] == [offset]
    assert result["crc_status"] == "fail"
    assert not result["parser"]["verified"]
    assert "crc_failed" in result["parser"]["warnings"]
    assert [item["name"] for item in result["annotations"] if item["differs"]] == [
        "main_carrier"
    ]


def test_msb_lsb_and_bounds():
    assert bit_value("0011", 1, 3, "msb") == 3
    assert bit_value("0011", 1, 3, "lsb") == 6
    with pytest.raises(InputError, match="outside"):
        bit_value("00", 1, 2)
    with pytest.raises(InputError, match="expected at most"):
        parse_mac("01x")


@pytest.mark.parametrize(
    ("bits", "status"),
    [
        ("", "incomplete"),
        ("1", "incomplete"),
        ("10", "incomplete"),
        ("10101", "unsupported"),
        ("1001", "unsupported"),
        ("1000", "incomplete"),
        ("1000" + "0" * 121, "malformed"),
        ("0110", "unsupported"),
    ],
)
def test_malformed_and_unknown(bits, status):
    assert parse_mac(bits, "pass")["status"] == status
    assert not parse_mac(bits, "pass")["verified"]


def test_preserves_reserved_broadcast_and_tail():
    result = parse_mac("10110011")
    assert result["warnings"] == ["reserved_broadcast_type"]
    assert result["uninterpreted_bits"] == "0011"
    assert result["message_type"] is None


def test_max_power_reserved(vectors):
    fixture, _ = load_fixture(vectors / "sysinfo-baseline.json")
    bits = fixture["expected_bits"]
    result = parse_mac(bits[:28] + "000" + bits[31:], "pass")
    assert result["fields"]["max_tx_power_code"]["state"] == "reserved"
    assert not result["verified"]


def test_open_bit_formats_are_explicit():
    assert verify_mac_crc("0" * 139) == "unknown"
    assert (
        inspect({"format": "mac-type2-crc", "bits": "11", "scope": "synthetic"})[
            "status"
        ]
        == "malformed"
    )
