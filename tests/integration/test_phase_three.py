import pytest

from tetra_test.cli import main
from tetra_test.core import strict_json
from tetra_test.replay import DEFAULT_CONFIG, load_records, replay


@pytest.mark.parametrize(
    ("name", "count", "agreements", "rejected"),
    [
        ("downlink-multi-sysinfo", 5, 9, 0),
        ("downlink-no-valid-sysinfo", 3, 3, 2),
    ],
)
def test_third_bsch_reference(
    vectors, upstreams, tmp_path, name, count, agreements, rejected
):
    output = tmp_path / name
    run = replay(
        vectors / f"{name}.json", output, "differential", upstreams, DEFAULT_CONFIG
    )
    assert run["verdict"] == "pass"
    summary = run["bsch_reference"]
    assert summary["count"] == count
    assert summary["comparisons"]["exact_agreement"] == agreements
    assert summary["comparisons"]["both_rejected"] == rejected
    assert not summary["comparisons"]["incomplete"]
    publisher = output / "bsch.jsonl"
    rows = [strict_json(line) for line in publisher.read_bytes().splitlines()]
    assert rows[0]["interpretation"]["mle"]["offset_in_parent"] == 31
    assert rows[0]["interpretation"]["fields"]["colour_code"]["value"] == 7
    assert all(
        row["scope"] == "synthetic" and row["input_bit_length"] == 120 for row in rows
    )
    if rejected:
        last = rows[-1]
        assert last["crc_valid"] is False
        assert last["type1_bits"] is None
        assert last["interpretation"] is None
    assert main(["report", str(output), "--json"]) == 0
    publisher.write_text("{}\n")
    assert main(["report", str(output), "--json"]) == 2


def test_normal_sch_f_keeps_both_spans(vectors, upstreams, tmp_path):
    output = tmp_path / "normal"
    run = replay(
        vectors / "downlink-sch-f.json",
        output,
        "differential",
        upstreams,
        DEFAULT_CONFIG,
    )
    assert run["verdict"] == "pass"
    assert all(check["verdict"] == "pass" for check in run["block_checks"])
    observations = [
        strict_json(line)
        for line in (output / "blocks.jsonl").read_bytes().splitlines()
    ]
    normal = [row for row in observations if row["channel"] == "SCH/F"]
    assert len(normal) == 4
    for row in normal:
        offset = row["burst_start_bit"]
        assert row["input_spans"] == [
            {"start_bit": offset + 14, "bit_length": 216},
            {"start_bit": offset + 282, "bit_length": 216},
        ]
        assert row["input_bit_length"] == 432
        assert row["type1_bit_length"] == 268
        assert row["crc_status"] == ("pass" if offset == 1530 else "fail")


def test_framed_clear_llc_reference(vectors, tmp_path):
    fixture = vectors / "llc-bl-udata.json"
    output = tmp_path / "llc"
    run = replay(fixture, output, "reference", tmp_path, DEFAULT_CONFIG)
    assert run["verdict"] == "pass"
    (row,) = load_records(output)
    assert row["layer"] == "LLC"
    assert row["message_type"] == "BL-UDATA"
    assert row["crc_status"] == "unknown"
    assert row["interpretation"]["fields"]["tl_sdu"]["value"] == "10100"
    assert main(["inspect", str(fixture)]) == 0
