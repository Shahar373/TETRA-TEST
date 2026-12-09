import pytest

from tetra_test.cli import main
from tetra_test.core import canonical, load_fixture, sha256, strict_json

pytest.importorskip("numpy")


def test_iq_roundtrip_through_all_three_decoders(vectors, upstreams, tmp_path):
    source = vectors / "downlink-multi-sysinfo.json"
    capture = tmp_path / "capture"
    out = tmp_path / "out"
    assert main(["iq", "synthesize", str(source), "--out", str(capture)]) == 0
    assert (
        main(
            [
                "iq",
                "compare",
                str(capture),
                "--fixture",
                str(source),
                "--build-root",
                str(upstreams),
                "--out",
                str(out),
            ]
        )
        == 0
    )

    fixture, expected_file_sha = load_fixture(source)
    info = strict_json((out / "summary.json").read_bytes())
    assert info["fixture_sha256"] == expected_file_sha
    assert info["bits_sha256"] == fixture["bits_sha256"]
    assert info["iq_evidence"]["mismatched_bits"] == 0
    assert info["iq_evidence"]["manifest_sha256"] == sha256(
        (capture / "iq.json").read_bytes()
    )
    assert info["bsch_reference"]["comparisons"]["exact_agreement"] == 9
    assert info["verdict"] == "pass"
    assert main(["report", str(out), "--json"]) == 0
    (out / "recovered-type5.txt").write_text("0")
    assert main(["report", str(out)]) == 2


def test_decoder_agreement_does_not_hide_a_type5_error(vectors, upstreams, tmp_path):
    source = vectors / "downlink-baseline.json"
    fixture, expected_file_sha = load_fixture(source)
    # Flip one coded BSCH bit in the third SYNC burst. The channel decoder can correct it.
    offset = 1020 + 94 + 10
    alt = tmp_path / "altered.json"
    original = fixture["bits"]
    flipped = "0" if original[offset] == "1" else "1"
    modified = original[:offset] + flipped + original[offset + 1 :]
    alt.write_bytes(
        canonical(
            {
                **fixture,
                "bits": modified,
                "bits_sha256": sha256(modified.encode("ascii")),
            }
        )
    )
    capture = tmp_path / "capture"
    assert main(["iq", "synthesize", str(alt), "--out", str(capture)]) == 0
    metadata = capture / "iq.json"
    manifest = strict_json(metadata.read_bytes())
    metadata.write_bytes(canonical({**manifest, "fixture_sha256": expected_file_sha}))
    out = tmp_path / "out"
    assert (
        main(
            [
                "iq",
                "compare",
                str(capture),
                "--fixture",
                str(source),
                "--build-root",
                str(upstreams),
                "--out",
                str(out),
            ]
        )
        == 1
    )
    info = strict_json((out / "summary.json").read_bytes())
    assert all(item["verdict"] == "pass" for item in info["golden_checks"])
    assert info["iq_evidence"]["mismatched_bits"] == 1
    assert info["iq_evidence"]["first_mismatch"] == offset
    blocks = [
        strict_json(line) for line in (out / "bsch.jsonl").read_bytes().splitlines()
    ]
    corrected = next(block for block in blocks if block["burst_start_bit"] == 1020)
    assert corrected["distance"] == 1
    assert corrected["crc_valid"] is True
    assert all(peer["agreement"] == "exact_agreement" for peer in corrected["upstream"])
    assert info["iq_evidence"]["reference_bits_sha256"] == fixture["bits_sha256"]
    assert info["bits_sha256"] == sha256(modified.encode("ascii"))
    assert info["verdict"] == "fail"


def test_blind_resampled_iq_and_laboratory_replay(vectors, upstreams, tmp_path):
    pytest.importorskip("scipy")
    source = vectors / "downlink-blind-multi.json"
    capture = tmp_path / "capture"
    assert (
        main(
            [
                "iq",
                "synthesize",
                str(source),
                "--blind",
                "--leading-symbols",
                "383",
                "--sample-rate-hz",
                "250000",
                "--out",
                str(capture),
            ]
        )
        == 0
    )
    out = tmp_path / "golden"
    build = ["--build-root", str(upstreams)]
    assert (
        main(
            [
                "iq",
                "compare",
                str(capture),
                "--fixture",
                str(source),
                "--out",
                str(out),
                *build,
            ]
        )
        == 0
    )
    summary = strict_json((out / "summary.json").read_bytes())
    assert summary["iq_evidence"]["mismatched_bits"] == 0
    assert summary["bsch_reference"]["comparisons"]["exact_agreement"] == 9
    rows = [
        strict_json(row) for row in (out / "records.jsonl").read_bytes().splitlines()
    ]
    assert len(rows) == 4

    sample_file = capture / "signal.cf32"
    args = [
        "iq",
        "lab-replay",
        str(sample_file),
        "--sample-rate-hz",
        "250000",
        "--max-bursts",
        "5",
        *build,
    ]
    with pytest.raises(SystemExit, match="2"):
        main([*args, "--out", str(tmp_path / "unapproved")])
    a, b = tmp_path / "lab-a", tmp_path / "lab-b"
    for path in (a, b):
        assert main([*args, "--approved-lab-plaintext", "--out", str(path)]) == 2
        assert main(["report", str(path), "--json"]) == 0
    lab_summary = strict_json((a / "summary.json").read_bytes())
    assert lab_summary == strict_json((b / "summary.json").read_bytes())
    assert lab_summary["verdict"] == "inconclusive"
    assert lab_summary["bsch_reference"]["comparisons"]["exact_agreement"] == 9
    evidence = lab_summary["iq_evidence"]
    assert evidence["scope"] == "lab-plaintext"
    assert evidence["mismatched_bits"] is None
    assert evidence["reference_bits_sha256"] is None
    assert evidence["samples_sha256"] == sha256(sample_file.read_bytes())
    assert evidence["bit_count"] == 5 * 510
    derived = a / "laboratory-type5.json"
    assert sha256(derived.read_bytes()) == lab_summary["fixture_sha256"]
    fixture, _ = load_fixture(source)
    assert (a / "recovered-type5.txt").read_text() == fixture["bits"][: 5 * 510]
    derived.write_bytes(derived.read_bytes() + b"\n")
    assert main(["report", str(a)]) == 2
