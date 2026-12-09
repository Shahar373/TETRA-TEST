import pytest

from tetra_test.cli import main
from tetra_test.core import InputError, canonical, load_fixture, strict_json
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
    assert [check["verdict"] for check in summary["block_checks"]] == ["pass", "pass"]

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


def test_zero_sysinfo_requires_and_preserves_rejection_evidence(
    vectors, upstreams, tmp_path
):
    fixture = vectors / "downlink-no-valid-sysinfo.json"
    out = tmp_path / "rejections"
    summary = replay(fixture, out, "differential", upstreams, DEFAULT_CONFIG)

    assert summary["verdict"] == "pass"
    assert all(row["bits"] is None for row in load_records(out))
    assert [check["verdict"] for check in summary["block_checks"]] == ["pass", "pass"]
    evidence = summary["block_evidence"]
    assert evidence["count"] == 10
    assert next(
        item["crc"]
        for item in evidence["comparisons"]
        if (item["burst_start_bit"], item["block_ordinal"]) == (1020, 1)
    ) == {"osmo-tetra": "fail", "tetra-kit": "fail"}
    assert main(["report", str(out)]) == 0

    missing = replay(
        fixture, tmp_path / "missing", "differential", tmp_path, DEFAULT_CONFIG
    )
    assert missing["verdict"] == "inconclusive"
    assert [check["verdict"] for check in missing["block_checks"]] == [
        "inconclusive",
        "inconclusive",
    ]


def test_decoder_agreement_can_fail_a_golden_crc(vectors, upstreams, tmp_path):
    fixture, _ = load_fixture(vectors / "downlink-multi-sysinfo.json")
    fixture["expected_sync"][3]["sch_hd_crc"] = "pass"
    wrong = tmp_path / "wrong-golden.json"
    wrong.write_bytes(canonical(fixture))

    outcome = replay(
        wrong, tmp_path / "wrong-result", "differential", upstreams, DEFAULT_CONFIG
    )
    assert outcome["verdict"] == "fail"
    assert [item["category"] for item in outcome["comparisons"]] == [
        "exact_agreement"
    ] * 2
    assert all(
        item["category"] != "crc_disagreement"
        for item in outcome["block_evidence"]["comparisons"]
    )
    for check in outcome["block_checks"]:
        assert check["verdict"] == "fail"
        assert (
            check["detail"] == "SYNC offset 1553, block 2 expected pass, observed fail"
        )


@pytest.mark.parametrize(
    ("case", "message"),
    [
        ("no-sync", "empty SYSINFO expectation"),
        ("overlap", "nonoverlapping"),
        ("partial", "complete"),
        ("opaque", "clear Type 5 fixture"),
    ],
)
def test_invalid_block_expectations(vectors, tmp_path, case, message):
    fixture, _ = load_fixture(vectors / "downlink-no-valid-sysinfo.json")
    if case == "no-sync":
        del fixture["expected_sync"]
    elif case == "overlap":
        fixture["expected_sync"][1]["burst_start_bit"] = 509
    elif case == "partial":
        fixture["expected_sync"][-1]["burst_start_bit"] += 65
    else:
        fixture["scope"] = "opaque"

    path = tmp_path / "invalid.json"
    path.write_bytes(canonical(fixture))
    with pytest.raises(InputError, match=message):
        load_fixture(path)


def test_missing_expected_payload_with_verified_block_coverage(
    vectors, upstreams, tmp_path
):
    fixture, _ = load_fixture(vectors / "downlink-no-valid-sysinfo.json")
    baseline, _ = load_fixture(vectors / "downlink-baseline.json")
    fixture["expected_sysinfo"] = [
        {"burst_start_bit": 1020, "bits": baseline["expected_bits"]}
    ]
    path = tmp_path / "expected-missing.json"
    path.write_bytes(canonical(fixture))

    outcome = replay(
        path, tmp_path / "expected-missing", "differential", upstreams, DEFAULT_CONFIG
    )
    assert outcome["verdict"] == "fail"
    assert all(check["verdict"] == "pass" for check in outcome["block_checks"])
    assert all(check["verdict"] == "fail" for check in outcome["golden_checks"])
