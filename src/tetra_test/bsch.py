"""Hard-decision TMO phase-modulation BSCH only. EN 300 392-2 V3.8.1 §8."""

# Adapted from research/reference/protocol/bsch.py at 840cd5169fd837a2eca0d92ee744d1e8b00ac269.
from .core import InputError, require_bits

_GENERATORS = (0x13, 0x1D, 0x17, 0x1B)
_SCRAMBLER_TAPS = (1, 2, 4, 5, 7, 8, 10, 11, 12, 16, 22, 23, 26, 32)


def _crc(bits):
    register = 0xFFFF
    for bit in bits:
        mix = (register >> 15) ^ bit
        register = (register << 1) & 0xFFFF
        register ^= 0x1021 if mix else 0
    return register ^ 0xFFFF


def _scramble(bits):
    sequence = [1, 1] + [0] * 30
    for _ in bits:
        sequence.append(sum(sequence[-tap] for tap in _SCRAMBLER_TAPS) % 2)
    return [bit ^ mask for bit, mask in zip(bits, sequence[32:])]


def decode_bsch(bit_text):
    require_bits(bit_text, limit=120)
    if len(bit_text) != 120:
        raise InputError("BSCH Type 5 requires exactly 120 bits")
    descrambled = _scramble(list(map(int, bit_text)))
    deinterleaved = [descrambled[(11 * i) % 120] for i in range(1, 121)]
    # In each two-step mother-code group keep outputs (G1,G2) and then (G1).
    observations = []
    for index in range(0, 120, 3):
        observations.extend(
            (deinterleaved[index : index + 2], deinterleaved[index + 2 : index + 3])
        )
    survivors = {0: (0, 0, 1)}
    for received in observations:
        next_survivors = {}
        for state, (metric, path, count) in survivors.items():
            for bit in (0, 1):
                register = (state << 1) | bit
                target = register & 15
                expected = [
                    (register & g).bit_count() % 2 for g in _GENERATORS[: len(received)]
                ]
                distance = metric + sum(x != y for x, y in zip(expected, received))
                previous = next_survivors.get(target)
                candidate = (distance, (path << 1) | bit, count)
                if previous is None or distance < previous[0]:
                    next_survivors[target] = candidate
                elif distance == previous[0]:
                    next_survivors[target] = (
                        distance,
                        previous[1],
                        previous[2] + count,
                    )
        survivors = next_survivors
    distance, survivor, count = survivors[0]  # Four zero tail bits.
    decoded = f"{survivor:080b}"
    payload, check = decoded[:60], decoded[60:76]
    crc_ok = _crc(map(int, payload)) == int(check, 2)
    return {
        "type1_bits": payload,
        "received_crc": check,
        "crc_valid": crc_ok,
        "distance": distance,
        "unique_path": count == 1,
        "validation": "pass" if crc_ok and count == 1 else "fail",
    }
