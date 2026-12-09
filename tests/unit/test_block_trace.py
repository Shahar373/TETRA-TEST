import pytest

from tetra_test.adapters.block_trace import attach_coordinates, read_trace
from tetra_test.block_evidence import crc_comparisons
from tetra_test.core import InputError

BURST = """TETRA_TEST_SYNC 31
TETRA_TEST_CRC 1 60 pass
TETRA_TEST_CRC 2 124 fail
unrelated output
TETRA_TEST_SYNC_END
"""


def test_partial_failure_is_metadata_only_and_outside_payload_window():
    both = read_trace(BURST, 541)
    assert both[0][0]["input_start_bit"] == 125
    assert both[1][0]["input_start_bit"] == 313
    assert both[1][0]["crc_status"] == "fail"
    items = [{"lines": [4], "detail": {}}, {"lines": [6], "detail": {}}]
    attach_coordinates(items, both)
    assert all(not item["detail"] for item in items)
    attach_coordinates(items, read_trace(BURST.replace("124 fail", "124 pass"), 541))
    assert items[0]["detail"]["block_coordinate"] == {
        "burst_start_bit": 31,
        "block_ordinal": 2,
    }
    assert items[1]["detail"] == {}


@pytest.mark.parametrize(
    "stdout",
    [
        BURST.replace("SYNC 31", "SYNC 32"),
        BURST.replace("1 60 pass", "2 124 pass"),
        BURST.replace("2 124 fail", "2 60 fail"),
        BURST.replace("TETRA_TEST_SYNC_END\n", ""),
        BURST + BURST,
    ],
)
def test_invalid_trace_is_not_accepted(stdout):
    with pytest.raises(InputError):
        read_trace(stdout, 541)


def test_crc_changes_and_absence_are_distinct():
    events = read_trace(BURST, 541)
    reported = events[1][0]
    rows = [
        {**reported, "decoder": "osmo-tetra"},
        {**reported, "decoder": "tetra-kit", "crc_status": "pass"},
        {**events[0][0], "decoder": "tetra-kit"},
    ]
    items = crc_comparisons(rows, ["osmo-tetra", "tetra-kit"])
    assert [item["category"] for item in items] == [
        "incomplete_result",
        "crc_disagreement",
    ]
    assert items[0]["crc"]["osmo-tetra"] is None
