from pathlib import Path

import pytest

from tetra_test.cli import main
from tetra_test.core import InputError, load_fixture
from tetra_test.replay import DEFAULT_CONFIG, load_records, replay


@pytest.mark.parametrize("name", ["baseline", "offset"])
@pytest.mark.parametrize("mode", ["osmo-tetra", "tetra-kit", "differential"])
def test_real_offline_decoders(vectors, upstreams, tmp_path, mode, name):
    fixture_path = vectors / f"downlink-{name}.json"
    fixture, _ = load_fixture(fixture_path)
    out = tmp_path / mode
    summary = replay(fixture_path, out, mode, upstreams, DEFAULT_CONFIG)
    assert summary["verdict"] == "pass"
    rows = list(load_records(out))
    assert len(rows) == (2 if mode == "differential" else 1)
    for row in rows:
        assert row["bits"] == fixture["expected_bits"]
        assert row["crc_status"] == "pass"
        assert row["provenance"]["source_lines"]
        assert not row["interpretation"]["verified"]
    if mode == "differential":
        assert summary["comparisons"][0]["category"] == "exact_agreement"
    if mode in {"osmo-tetra", "differential"}:
        assert rows[0]["upstream"]["reported_dl_hz"] == (
            410000000 if name == "baseline" else 420018750
        )
    for execution in summary["executions"]:
        assert isinstance(execution["outputs"]["stdout"], str)
        assert execution["returncode"] == 0
        assert execution["binary_sha256"]
    assert main(["report", str(out), "--json"]) == 0


def snapshot(directory):
    return {path.name: path.read_bytes() for path in directory.iterdir()}


def test_replayed_upstream_files_are_byte_identical(vectors, upstreams, tmp_path):
    fixture = vectors / "downlink-baseline.json"
    left, right = (tmp_path / name for name in ("left", "right"))
    for location in (left, right):
        replay(fixture, location, "differential", upstreams, DEFAULT_CONFIG)
    assert snapshot(left) == snapshot(right)


def test_missing_binaries_report_inconclusive(vectors, tmp_path):
    outcome = replay(
        vectors / "downlink-baseline.json",
        tmp_path / "out",
        "differential",
        tmp_path,
        DEFAULT_CONFIG,
    )
    assert outcome["verdict"] == "inconclusive"
    assert [execution["status"] for execution in outcome["executions"]] == [
        "unavailable",
        "unavailable",
    ]
    assert outcome["comparisons"][0]["category"] == "incomplete_result"


def test_reference_is_deterministic_and_never_overwrites(vectors, tmp_path):
    source = vectors / "sysinfo-baseline.json"
    out, second = (tmp_path / name for name in ("out", "copied"))
    for path in (out, second):
        replay(source, path, "reference", tmp_path, DEFAULT_CONFIG)
    assert snapshot(out) == snapshot(second)
    with pytest.raises(FileExistsError):
        replay(source, out, "reference", tmp_path, DEFAULT_CONFIG)
    with (out / "records.jsonl").open("ab") as records:
        records.write(b"{}\n")
    with pytest.raises(InputError, match="extra records"):
        list(load_records(out))


def test_inspect_commands(vectors, tmp_path, capsys):
    fixture = vectors / "sysinfo-baseline.json"
    assert main(["fixture", "validate", str(fixture)]) == 0
    assert main(["inspect", str(fixture), "--field-significance", "lsb"]) == 0
    assert '"field_significance": "lsb"' in capsys.readouterr().out
    assert main(["inspect", str(vectors / "downlink-baseline.json")]) == 2


def test_decoder_attestation_detects_tamper(upstreams, tmp_path):
    from tetra_test.adapters.offline import PINS, find_executable

    pin = PINS["tetra-kit"]
    binary = tmp_path / pin["executable"]
    binary.parent.mkdir(parents=True)
    binary.write_bytes(b"tampered")
    binary.chmod(0o755)
    original = Path(upstreams) / pin["source_dir"] / "build-attestation.json"
    (tmp_path / pin["source_dir"] / original.name).write_bytes(original.read_bytes())
    assert find_executable("tetra-kit", tmp_path)[0] is None
