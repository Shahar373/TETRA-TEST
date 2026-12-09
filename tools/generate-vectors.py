"""Regenerate fixed receive-side decoder inputs and independent golden values.

EN 300 392-2 V2.3.2 §8.2/8.3 (block coding), §9.4.4 (test framing),
§18.4.2 and §21.4.4 (MAC/MLE fields). This script generates a finite
test corpus with invented parameters and no subscriber/user payload.
"""

import binascii
import hashlib
import json
from pathlib import Path

VECTORS = Path(__file__).resolve().parents[1] / "tests/vectors"
CELL_SEED = (1 << 22) | (1 << 8) | (7 << 2) | 3
BOUNDARY_TRAINING = "1011011100000110101101"


def pack_fields(*fields):
    return "".join(f"{value:0{width}b}" for value, width in fields)


def crc_bits(data):
    # Byte-aligned prefix evaluated by the standard-library implementation.
    full_octets = len(data) // 8
    prefix = bytes(int(data[i : i + 8], 2) for i in range(0, full_octets * 8, 8))
    register = binascii.crc_hqx(prefix, 0xFFFF)
    for char in data[full_octets * 8 :]:
        register = (
            (register << 1) ^ (0x1021 if ((register >> 15) != int(char)) else 0)
        ) & 0xFFFF
    return f"{register ^ 0xFFFF:016b}"


def xor_scrambling(data, init):
    state = init
    taps = sum(
        1 << (32 - index)
        for index in (32, 26, 23, 22, 16, 12, 11, 10, 8, 7, 5, 4, 2, 1)
    )
    out = []
    for bit in data:
        new_bit = (state & taps).bit_count() % 2
        state = (state >> 1) + (new_bit << 31)
        out.append(str(int(bit) ^ new_bit))
    return "".join(out)


def coded_block(pdu, parameter, init, damaged_crc=False):
    crc = crc_bits(pdu)
    if damaged_crc:
        crc = f"{int(crc, 2) ^ 1:016b}"
    register = 0
    encoded = []
    block = pdu + crc + "0000"
    for i, bit in enumerate(block):
        register = ((register << 1) | int(bit)) & 31
        polys = (0b10011, 0b11101) if i % 2 == 0 else (0b10011,)
        encoded.extend(
            str((register & polynomial).bit_count() % 2) for polynomial in polys
        )
    interleaved = ["0"] * len(encoded)
    for i, bit in enumerate(encoded, start=1):
        interleaved[(parameter * i) % len(encoded)] = bit
    return xor_scrambling(interleaved, init)


def burst(sysinfo, damaged_crc, *, damaged_bsch=False):
    # Fixed invented cell code: colour 7, MCC 1, MNC 1, TN 1, FN 18, MN 2.
    sync = pack_fields(
        (0, 4), (7, 6), (0, 2), (18, 5), (2, 6), (0, 8), (1, 10), (1, 14), (0, 5)
    )
    sync_training = "11000001100111001110100111000001100111"
    frequency = "1" * 8 + "0" * 64 + "1" * 8
    aach = xor_scrambling("0" * 30, CELL_SEED)
    # Phase adjustment placeholders are sufficient for the hard-bit receiver
    # fixture. They have no phase-modulator or waveform semantics here.
    result = (
        BOUNDARY_TRAINING[10:]
        + "00"
        + frequency
        + coded_block(sync, 11, 3, damaged_bsch)
        + sync_training
        + aach
        + coded_block(sysinfo, 101, CELL_SEED, damaged_crc)
        + "00"
        + BOUNDARY_TRAINING[:10]
    )
    assert len(result) == 510
    return result


def normal_burst(damaged_crc):
    """Fixed SCH/F hard bits with a null MAC address and no user data."""
    data = coded_block("0" * 268, 103, CELL_SEED, damaged_crc)
    aach = xor_scrambling("0" * 30, CELL_SEED)
    training_n = "1101000011101001110100"
    frame = (
        BOUNDARY_TRAINING[10:]
        + "00"
        + data[:216]
        + aach[:14]
        + training_n
        + aach[14:]
        + data[216:]
        + "00"
        + BOUNDARY_TRAINING[:10]
    )
    assert len(frame) == 510
    return frame


def save(
    name, fmt, bits, expected, description, *, expected_sync=None, expected_sch_f=None
):
    payload = {
        "schema_version": 1,
        "fixture_id": name,
        "format": fmt,
        "scope": "synthetic",
        "description": description,
        "bit_length": len(bits),
        "bits": bits,
        "bits_sha256": hashlib.sha256(bits.encode()).hexdigest(),
        "expected_bits": expected,
    }
    if isinstance(expected, list):
        del payload["expected_bits"]
        payload["expected_sysinfo"] = expected
    if expected_sync is not None:
        payload["expected_sync"] = expected_sync
    if expected_sch_f is not None:
        payload["expected_sch_f"] = expected_sch_f
    (VECTORS / f"{name}.json").write_text(json.dumps(payload, indent=2) + "\n")


def expected_burst(offset, bsch_crc, sch_hd_crc, *, acquisition=False):
    return {
        "burst_start_bit": offset,
        "bsch_crc": bsch_crc,
        "sch_hd_crc": sch_hd_crc,
        "observed_by": ["tetra-kit"] if acquisition else ["osmo-tetra", "tetra-kit"],
    }


def main():
    pdus = {}
    for name, carrier, offset, area in (
        ("baseline", 400, 0, 0),
        ("offset", 801, 2, 12),
    ):
        sysinfo = pack_fields(
            (2, 2),
            (0, 2),
            (carrier, 12),
            (4, 4),
            (offset, 2),
            (0, 3),
            (0, 1),
            (0, 2),
            (1, 3),
            (0, 4),
            (0, 4),
            (0, 4),
            (0, 1),
            (2, 16),
            (0, 2),
            (0, 20),
            (area, 14),
            (0xFFFF, 16),
            (0, 12),
        )
        pdus[name] = sysinfo
        save(
            f"sysinfo-{name}",
            "mac-type2-crc",
            sysinfo + crc_bits(sysinfo),
            sysinfo,
            "Synthetic SYSINFO and complemented CRC-16, with the independently assembled Type 1 bits",
        )
        stream = (
            burst(sysinfo, True)
            + burst(sysinfo, True)
            + burst(sysinfo, False)
            + "0" * 64
        )
        save(
            f"downlink-{name}",
            "dl-continuous-type5",
            stream,
            sysinfo,
            "Two SYNC acquisition bursts with bad SYSINFO CRC, then one clean SYSINFO and drain bits",
        )

    baseline, alternate = pdus["baseline"], pdus["offset"]
    prefix = "0" * 23
    stream = (
        prefix
        + burst(baseline, True) * 2
        + burst(baseline, False)
        + burst(alternate, True)
        + burst(alternate, False)
        + burst(baseline, False)[:211]
    )
    save(
        "downlink-multi-sysinfo",
        "dl-continuous-type5",
        stream,
        [
            {"burst_start_bit": 1043, "bits": baseline},
            {"burst_start_bit": 2063, "bits": alternate},
        ],
        "Two distinct clean SYSINFO PDUs with shifted coordinates, three damaged CRC blocks and a partial final burst",
        expected_sync=[
            expected_burst(23, "pass", "fail", acquisition=True),
            expected_burst(533, "pass", "fail"),
            expected_burst(1043, "pass", "pass"),
            expected_burst(1553, "pass", "fail"),
            expected_burst(2063, "pass", "pass"),
        ],
    )
    aligned = stream[len(prefix) :] + "0"
    save(
        "downlink-blind-multi",
        "dl-continuous-type5",
        aligned,
        [
            {"burst_start_bit": 1020, "bits": baseline},
            {"burst_start_bit": 2040, "bits": alternate},
        ],
        "Burst-aligned two-message fixture for blind acquisition and sample-rate conversion",
        expected_sync=[
            expected_burst(0, "pass", "fail", acquisition=True),
            expected_burst(510, "pass", "fail"),
            expected_burst(1020, "pass", "pass"),
            expected_burst(1530, "pass", "fail"),
            expected_burst(2040, "pass", "pass"),
        ],
    )
    rejected = (
        burst(baseline, True) * 2 + burst(alternate, True, damaged_bsch=True) + "0" * 64
    )
    save(
        "downlink-no-valid-sysinfo",
        "dl-continuous-type5",
        rejected,
        [],
        "Synthetic acquisition and CRC rejection on both block types with zero accepted SYSINFO PDUs",
        expected_sync=[
            expected_burst(0, "pass", "fail", acquisition=True),
            expected_burst(510, "pass", "fail"),
            expected_burst(1020, "fail", "fail"),
        ],
    )

    sch_stream = burst(baseline, True) * 2 + burst(baseline, False)
    sch_stream += normal_burst(False) + normal_burst(True) + "0" * 64
    save(
        "downlink-sch-f",
        "dl-continuous-type5",
        sch_stream,
        [{"burst_start_bit": 1020, "bits": baseline}],
        "Continuous downlink fixture with one accepted and one rejected SCH/F block across two input spans",
        expected_sync=[
            expected_burst(0, "pass", "fail", acquisition=True),
            expected_burst(510, "pass", "fail"),
            expected_burst(1020, "pass", "pass"),
        ],
        expected_sch_f=[
            {
                "burst_start_bit": 1530,
                "crc": "pass",
                "observed_by": ["osmo-tetra", "tetra-kit"],
            },
            {
                "burst_start_bit": 2040,
                "crc": "fail",
                "observed_by": ["osmo-tetra", "tetra-kit"],
            },
        ],
    )
    save(
        "llc-bl-udata",
        "llc-pdu",
        "001010100",
        "001010100",
        "Framed clear BL-UDATA with a five-bit synthetic TL-SDU",
    )


if __name__ == "__main__":
    main()
