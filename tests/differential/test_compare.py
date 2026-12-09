import pytest

from tetra_test.analysis import compare


def obs(**updates):
    return {
        "stage": "mac-type1",
        "parser_status": "parsed",
        "bits": "1000",
        "bit_length": 4,
        "layer": "MAC",
        "message_type": "SYSINFO",
        "crc_status": "pass",
        **updates,
    }


@pytest.mark.parametrize(
    ("changes", "category"),
    [
        ({}, "exact_agreement"),
        ({"upstream": {"representation": "hex"}}, "representation_difference"),
        ({"parser_status": "unsupported"}, "unsupported_feature"),
        ({"bits": "1111"}, "parser_disagreement"),
        ({"crc_status": "fail"}, "crc_disagreement"),
        ({"crc_status": "unknown"}, "incomplete_result"),
        ({"stage": "input"}, "incomplete_result"),
        ({"parser_status": "malformed"}, "invalid_input"),
    ],
)
def test_comparison_classes(changes, category):
    assert compare([obs()], [obs(**changes)])[0]["category"] == category


def test_unequal_counts_stay_unpaired():
    assert compare([obs(), obs()], [obs()])[0]["category"] == "incomplete_result"


def test_review_evidence_is_required(vectors, tmp_path):
    from tetra_test.analysis import finding
    from tetra_test.core import InputError
    from tetra_test.replay import DEFAULT_CONFIG, replay

    finding_without_basis = finding("specification_ambiguity", None, (), "Two readings")
    fixture = vectors / "downlink-baseline.json"
    out = tmp_path / "out"
    with pytest.raises(InputError, match="references"):
        replay(
            fixture,
            out,
            "differential",
            tmp_path,
            DEFAULT_CONFIG,
            review=[finding_without_basis],
        )
    review = finding(
        "specification_ambiguity",
        None,
        ("option_contents",),
        "Review pending",
        ("ETSI EN 300 392-2 V2.3.2 §21.4.4.1",),
    )
    summary = replay(
        fixture, out, "differential", tmp_path, DEFAULT_CONFIG, review=[review]
    )
    assert summary["verdict"] == "inconclusive"
    assert summary["comparisons"][-1] == review


def test_equal_counts_with_different_offsets_do_not_pair():
    from tetra_test.analysis import compare_payloads

    left = obs(
        upstream={"block_coordinate": {"burst_start_bit": 510, "block_ordinal": 2}}
    )
    right = obs(
        upstream={"block_coordinate": {"burst_start_bit": 1020, "block_ordinal": 2}}
    )
    results = compare_payloads([left], [right])
    assert [item["category"] for item in results] == ["incomplete_result"] * 2
