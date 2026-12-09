from tetra_test.cli import main
from tetra_test.core import load_fixture, strict_json
from tetra_test.replay import DEFAULT_CONFIG, load_records, replay


def test_multiburst_coordinates_and_crc(vectors, upstreams, tmp_path):
    fixture_path = vectors / "downlink-multi-sysinfo.json"
    fixture, _ = load_fixture(fixture_path)
    out = tmp_path / "trace"
    summary = replay(fixture_path, out, "differential", upstreams, DEFAULT_CONFIG)
    assert summary["verdict"] == "pass"
    records = list(load_records(out))
    for decoder in ("osmo-tetra", "tetra-kit"):
        observed = [
            {
                "burst_start_bit": row["upstream"]["block_coordinate"][
                    "burst_start_bit"
                ],
                "bits": row["bits"],
            }
            for row in records
            if row["decoder"] == decoder
        ]
        assert observed == fixture["expected_sysinfo"]
    assert [item["category"] for item in summary["comparisons"]] == [
        "exact_agreement"
    ] * 2
    assert summary["block_evidence"]["count"] == 18

    blocks = [
        strict_json(line) for line in (out / "blocks.jsonl").read_bytes().splitlines()
    ]
    assert {block["burst_start_bit"] for block in blocks} == {23, 533, 1043, 1553, 2063}
    assert all(
        block["input_start_bit"]
        == block["burst_start_bit"] + (94 if block["block_ordinal"] == 1 else 282)
        for block in blocks
    )
    assert sum(block["crc_status"] == "fail" for block in blocks) == 5
    assert {block["channel"] for block in blocks} == {"BSCH", "SCH/HD"}
    assert all("bits" not in block for block in blocks)
    comparisons = summary["block_evidence"]["comparisons"]
    assert [item["category"] for item in comparisons] == ["incomplete_result"] * 2 + [
        "exact_agreement"
    ] * 8
    assert comparisons[1]["crc"] == {"osmo-tetra": None, "tetra-kit": "fail"}
    assert main(["report", str(out), "--json"]) == 0

    (out / "blocks.jsonl").write_text("{}\n")
    assert main(["report", str(out)]) == 2
