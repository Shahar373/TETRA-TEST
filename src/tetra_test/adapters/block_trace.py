"""Reader for metadata emitted by the pinned offline instrumentation patches."""

import re

from ..core import InputError

BEGIN = re.compile(r"TETRA_TEST_(SYNC|NORMAL) ([0-9]{1,7})")
CRC = re.compile(r"TETRA_TEST_CRC ([012]) (60|124|268) (pass|fail)")
BSCH_LINES = {
    "osmo-tetra": re.compile(r"SB1\s+.*?type1:\s*([01]{60})\s*"),
    "tetra-kit": re.compile(
        r"DEBUG\s+::service_upper_mac\s+- mac_channel = BSCH data = ([01]{60})[01]{20}\s*"
    ),
}

# Zero-based offsets from EN 300 392-2 V2.3.2 §9.4.4.2.6, table 22.
LAYOUT = {
    "SYNC": {1: ("BSCH", ((94, 120),), 60), 2: ("SCH/HD", ((282, 216),), 124)},
    "NORMAL": {0: ("SCH/F", ((14, 216), (282, 216)), 268)},
}


def read_trace(stdout, input_length, decoder=None):
    """Return closed block observations and the end line of their diagnostic span."""
    events = []
    pending = []
    burst = burst_kind = None
    last_end = 0
    bsch_line = BSCH_LINES.get(decoder)
    for line_number, line in enumerate(stdout.splitlines(), start=1):
        if not line.startswith("TETRA_TEST_"):
            if (
                burst_kind == "SYNC"
                and len(pending) == 1
                and pending[0]["crc_status"] == "pass"
                and bsch_line
            ):
                item = bsch_line.fullmatch(line)
                if item:
                    if "bsch_type1_bits" in pending[0]:
                        raise InputError(
                            f"duplicate BSCH payload on stdout line {line_number}"
                        )
                    pending[0]["bsch_type1_bits"] = item[1]
                    pending[0]["bsch_payload_stdout_line"] = line_number
            continue
        start = BEGIN.fullmatch(line)
        crc = CRC.fullmatch(line)
        if start:
            offset = int(start[2])
            if burst is not None or offset < last_end or offset + 510 > input_length:
                raise InputError(
                    f"invalid burst coordinate on stdout line {line_number}"
                )
            burst, burst_kind = offset, start[1]
        elif crc and burst is not None:
            ordinal, bit_length = int(crc[1]), int(crc[2])
            layout = LAYOUT[burst_kind]
            if len(pending) >= len(layout) or ordinal != tuple(layout)[len(pending)]:
                raise InputError(
                    f"invalid CRC block ordinal on stdout line {line_number}"
                )
            channel, spans, decoded = layout[ordinal]
            if bit_length != decoded:
                raise InputError(
                    f"invalid CRC block layout on stdout line {line_number}"
                )
            pending.append(
                {
                    "burst_start_bit": burst,
                    "block_ordinal": ordinal,
                    "input_start_bit": burst + spans[0][0],
                    "input_bit_length": sum(length for _, length in spans),
                    "type1_bit_length": decoded,
                    "channel": channel,
                    "crc_status": crc[3],
                    "stdout_line": line_number,
                }
            )
            if len(spans) > 1:
                pending[-1]["input_spans"] = [
                    {"start_bit": burst + offset, "bit_length": length}
                    for offset, length in spans
                ]
        elif (
            burst is not None
            and line == f"TETRA_TEST_{burst_kind}_END"
            and (burst_kind == "NORMAL" or len(pending) == len(LAYOUT[burst_kind]))
        ):
            events.extend((item, line_number) for item in pending)
            last_end, burst, burst_kind = burst + 510, None, None
            pending.clear()
        else:
            raise InputError(f"invalid block trace on stdout line {line_number}")
    if burst is not None:
        raise InputError("incomplete block trace")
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
