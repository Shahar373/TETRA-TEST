import pytest

from tetra_test.core import InputError, canonical, load_fixture, strict_json, validate
from tetra_test.replay import DEFAULT_CONFIG, load_records, replay


def test_fixture_schema_and_hash(vectors, tmp_path):
    source = vectors / "sysinfo-offset.json"
    fixture, digest = load_fixture(source)
    altered = tmp_path / "changed.json"
    altered.write_bytes(canonical({**fixture, "bit_length": 0}))
    with pytest.raises(InputError, match="bit length"):
        load_fixture(altered)
    altered.write_bytes(canonical({**fixture, "bits_sha256": digest}))
    with pytest.raises(InputError, match="does not match"):
        load_fixture(altered)
    altered.write_bytes(canonical({**fixture, "bits": "nan"}))
    with pytest.raises(InputError, match="pattern"):
        load_fixture(altered)


@pytest.mark.parametrize("payload", [b'{"x":0,"x":1}', b'{"x":NaN}', b"\xff", b"[[["])
def test_strict_json(payload):
    with pytest.raises(InputError, match="invalid JSON"):
        strict_json(payload)


def test_zero_and_unavailable_have_different_values(vectors, tmp_path):
    output = tmp_path / "out"
    summary = replay(
        vectors / "sysinfo-baseline.json", output, "reference", tmp_path, DEFAULT_CONFIG
    )
    (row,) = load_records(output)
    assert summary["record_count"] == 1
    assert row["interpretation"]["fields"]["location_area"]["value"] == 0
    assert row["upstream"] is None
    assert row["sequence"] == 0
    with pytest.raises(InputError, match="additionalProperties"):
        validate("record", {**row, "extra": True})
    with pytest.raises(InputError, match="type"):
        validate("record", {**row, "bits": 0})


def test_logically_opaque_cannot_carry_export_bits(vectors, tmp_path):
    fixture, _ = load_fixture(vectors / "sysinfo-baseline.json")
    fixture.pop("expected_bits")
    fixture["scope"] = "opaque"
    manifest = tmp_path / "input.json"
    manifest.write_bytes(canonical(fixture))
    output = tmp_path / "out"
    summary = replay(manifest, output, "reference", tmp_path, DEFAULT_CONFIG)
    (row,) = load_records(output)
    assert summary["verdict"] == "inconclusive"
    assert row["bits"] is None
    assert row["interpretation"] is None
    assert row["bit_length"] == 140
    with pytest.raises(InputError, match="type"):
        validate("record", {**row, "bits": "0"})
