"""Reader for metadata emitted by the pinned offline instrumentation patches."""

import re

from ..core import InputError

BEGIN = re.compile(r"TETRA_TEST_SYNC ([0-9]{1,7})")
CRC = re.compile(r"TETRA_TEST_CRC ([12]) (60|124) (pass|fail)")
END = "TETRA_TEST_SYNC_END"

# Zero-based offsets from EN 300 392-2 V2.3.2 §9.4.4.2.6, table 22.
LAYOUT = {
    1: ("BSCH", 94, 120, 60),
    2: ("SCH/HD", 282, 216, 124),
}


def read_trace(stdout, input_length):
    """Return closed block observations and the end line of their diagnostic span."""
    events = []
    pending = []
    burst = None
    last_burst = -1
    for line_number, line in enumerate(stdout.splitlines(), start=1):
        if not line.startswith("TETRA_TEST_"):
            continue
        start = BEGIN.fullmatch(line)
        crc = CRC.fullmatch(line)
        if start:
            offset = int(start[1])
            if burst is not None or offset <= last_burst or offset + 510 > input_length:
                raise InputError(
                    f"invalid SYNC burst coordinate on stdout line {line_number}"
                )
            burst = offset
        elif crc and burst is not None:
            ordinal, bit_length = int(crc[1]), int(crc[2])
            channel, offset, encoded, decoded = LAYOUT[ordinal]
            if ordinal != len(pending) + 1 or bit_length != decoded:
                raise InputError(
                    f"invalid CRC block layout on stdout line {line_number}"
                )
            pending.append(
                {
                    "burst_start_bit": burst,
                    "block_ordinal": ordinal,
                    "input_start_bit": burst + offset,
                    "input_bit_length": encoded,
                    "type1_bit_length": decoded,
                    "channel": channel,
                    "crc_status": crc[3],
                    "stdout_line": line_number,
                }
            )
        elif line == END and burst is not None and len(pending) == len(LAYOUT):
            events.extend((item, line_number) for item in pending)
            last_burst, burst = burst, None
            pending.clear()
        else:
            raise InputError(f"invalid block trace on stdout line {line_number}")
    if burst is not None:
        raise InputError("incomplete SYNC block trace")
    return events


def attach_coordinates(observations, trace):
    """Link payload observations to accepted SB2 spans, using actual source lines."""
    sb2 = [(event, end) for event, end in trace if event["block_ordinal"] == 2]
    index = 0
    for observation in observations:
        first, last = observation["lines"][0], observation["lines"][-1]
        while index < len(sb2) and sb2[index][1] < first:
            index += 1
        if index == len(sb2):
            break
        block, end = sb2[index]
        if block["stdout_line"] < first <= last < end and block["crc_status"] == "pass":
            observation["detail"]["block_coordinate"] = {
                "burst_start_bit": block["burst_start_bit"],
                "block_ordinal": 2,
            }
