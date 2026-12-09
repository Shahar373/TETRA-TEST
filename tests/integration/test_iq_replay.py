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
