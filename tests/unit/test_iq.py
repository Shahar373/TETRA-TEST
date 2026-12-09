from pathlib import Path

import pytest

from tetra_test.core import InputError, canonical, load_fixture, sha256, strict_json
from tetra_test.iq import SYMBOL_RATE, _symbols, recover, recover_lab, synthesize

np = pytest.importorskip("numpy")


def emit_capture(fixture_path, output, **overrides):
    settings = {
        "sps": 8,
        "sample_offset": 3,
        "frequency_hz": 900,
        "snr_db": 20,
        "seed": 172,
    }
    settings.update(overrides)
    return synthesize(fixture_path, output, **settings)


def test_differential_table_independent_phase_oracle():
    wave = _symbols("00011011")
    relative = wave[1:] * wave[:-1].conj()
    # Values from ETSI table 5.1 expressed as independent complex quadrants.
    expected = np.array([1 + 1j, -1 + 1j, 1 - 1j, -1 - 1j]) / np.sqrt(2)
    assert np.allclose(relative, expected, atol=1e-12)


@pytest.mark.parametrize(
    ("sps", "phase", "offset", "snr"),
    [
        (4, 3, -1200, 14),
        (8, 5, 1350, 15),
        (16, 15, 1700, 18),
        (4, 0, 0, 32),
    ],
)
def test_timing_and_frequency_recovery(vectors, tmp_path, sps, phase, offset, snr):
    path = vectors / "downlink-multi-sysinfo.json"
    fixture, digest = load_fixture(path)
    output = tmp_path / "wave"
    manifest = emit_capture(
        path, output, sps=sps, sample_offset=phase, frequency_hz=offset, snr_db=snr
    )
    recovered = recover(output, fixture, digest)
    assert recovered.bits == fixture["bits"]
    assert recovered.evidence["sample_rate_hz"] == SYMBOL_RATE * sps
    assert (
        recovered.evidence["reference_sample"]
        == manifest["reference_window_start"] + phase
    )
    assert recovered.evidence["estimated_frequency_hz"] == pytest.approx(offset, abs=35)
    assert recovered.evidence["mismatched_bits"] == 0


def test_capture_rejects_invalid_and_unbound_input(vectors, tmp_path):
    source = vectors / "downlink-baseline.json"
    fixture, digest = load_fixture(source)
    capture = tmp_path / "capture"
    emit_capture(source, capture)
    wrong, wrong_digest = load_fixture(vectors / "downlink-offset.json")
    with pytest.raises(InputError, match="different Type 5 fixture"):
        recover(capture, wrong, wrong_digest)
    with pytest.raises(InputError, match="synthetic continuous downlink"):
        recover(capture, {**fixture, "scope": "opaque"}, digest)
    with pytest.raises(FileExistsError):
        emit_capture(source, capture)
    iq_file = capture / "signal.cf32"
    iq_file.write_bytes(iq_file.read_bytes() + b"x")
    with pytest.raises(InputError, match="byte count"):
        recover(capture, fixture, digest)


@pytest.mark.parametrize(
    ("case", "message"),
    [
        ("hash", "SHA-256"),
        ("not-finite", "finite"),
        ("silence", "no signal energy"),
        ("clipped-window", "symbol window"),
        ("noise", "differential coherence"),
    ],
)
def test_capture_integrity_and_signal_validation(vectors, tmp_path, case, message):
    source = vectors / "downlink-multi-sysinfo.json"
    fixture, digest = load_fixture(source)
    capture = tmp_path / "signal"
    emit_capture(source, capture, snr_db=-12 if case == "noise" else 20)
    metadata = capture / "iq.json"
    manifest = strict_json(metadata.read_bytes())
    iq_file = capture / "signal.cf32"
    if case == "clipped-window":
        manifest["reference_window_start"] = manifest["sample_count"] - 1
    elif case != "noise":
        raw = iq_file.read_bytes()
        if case == "silence":
            raw = bytes(len(raw))
        elif case == "not-finite":
            raw = np.array([complex(float("nan"), 0)], dtype="<c8").tobytes() + raw[8:]
        else:
            raw = bytes([raw[0] ^ 1]) + raw[1:]
        iq_file.write_bytes(raw)
        if case != "hash":
            manifest["samples_sha256"] = sha256(raw)
    metadata.write_bytes(canonical(manifest))
    with pytest.raises(InputError, match=message):
        recover(capture, fixture, digest)


def test_synthesis_is_deterministic(vectors, tmp_path):
    source = vectors / "downlink-baseline.json"
    a, b = tmp_path / "a", tmp_path / "b"
    emit_capture(source, a)
    emit_capture(source, b)
    assert {p.name: p.read_bytes() for p in Path(a).iterdir()} == {
        p.name: p.read_bytes() for p in Path(b).iterdir()
    }


@pytest.mark.parametrize(
    "override", [{"frequency_hz": float("nan")}, {"snr_db": float("inf")}]
)
def test_nonfinite_synthesis_parameters(vectors, tmp_path, override):
    with pytest.raises(InputError, match="must be finite"):
        emit_capture(vectors / "downlink-baseline.json", tmp_path / "bad", **override)


@pytest.mark.parametrize(
    ("rate", "lead", "delay", "offset"),
    [
        (144_000, 0, 7, 0),
        (144_000, 731, 5, -1200),
        (96_000, 297, 6, 700),
        (250_000, 383, 3, 900),
        (1_000_000, 1677, 5, -1300),
    ],
)
def test_sync_acquisition_without_timing_prior(
    vectors, tmp_path, rate, lead, delay, offset
):
    pytest.importorskip("scipy")
    source = vectors / "downlink-blind-multi.json"
    capture = tmp_path / "capture"
    manifest = emit_capture(
        source,
        capture,
        blind=True,
        leading_symbols=lead,
        sample_rate_hz=rate,
        sample_offset=delay,
        frequency_hz=offset,
    )
    assert manifest["acquisition"] == "sync"
    assert "reference_window_start" not in manifest
    assert "leading_symbols" not in manifest
    fixture, digest = load_fixture(source)
    result = recover(capture, fixture, digest)
    assert result.bits == fixture["bits"]
    assert result.evidence["acquisition"] == "sync"
    assert result.evidence["sample_rate_hz"] == rate
    assert result.evidence["processing_sample_rate_hz"] == 144_000
    expected_start = ((8 + lead) * 8 + delay) * rate / 144_000
    assert result.evidence["reference_sample"] == pytest.approx(
        expected_start, abs=1 + rate / 144_000
    )
    assert result.evidence["estimated_frequency_hz"] == pytest.approx(offset, abs=65)
    assert (result.scipy_version is not None) == (rate != 144_000)


def test_lab_capture_rejects_unapproved_or_malformed_input(vectors, tmp_path):
    with pytest.raises(InputError, match="approved plaintext"):
        recover_lab(
            tmp_path / "missing",
            sample_rate_hz=144_000,
            max_bursts=1,
            approved_plaintext=False,
        )
    source = vectors / "downlink-blind-multi.json"
    with pytest.raises(InputError, match="ratio outside"):
        emit_capture(
            source, tmp_path / "invalid-rate", blind=True, sample_rate_hz=250_001
        )
    path = tmp_path / "signal.cf32"
    path.write_bytes(b"x")
    settings = {"sample_rate_hz": 144_000, "max_bursts": 5, "approved_plaintext": True}
    with pytest.raises(InputError, match="complete I/Q sample pairs"):
        recover_lab(path, **settings)
    path.write_bytes(np.ones(10, dtype="<c8").tobytes())
    with pytest.raises(InputError, match="too short"):
        recover_lab(path, **settings)
    noise = np.random.default_rng(697).standard_normal((2, 4500))
    path.write_bytes((noise[0] + 1j * noise[1]).astype("<c8").tobytes())
    with pytest.raises(InputError, match="no complete SYNC"):
        recover_lab(path, **settings)


def test_sync_training_requires_passing_bsch_crc(vectors, tmp_path):
    source, _ = load_fixture(vectors / "downlink-no-valid-sysinfo.json")
    bits = source["bits"][1020:1530]
    path = tmp_path / "bad-bsch.json"
    path.write_bytes(
        canonical(
            {
                "schema_version": 1,
                "fixture_id": "bad-bsch",
                "scope": "synthetic",
                "format": "dl-continuous-type5",
                "description": "Complete SYNC burst with invalid BSCH CRC",
                "bit_length": len(bits),
                "bits": bits,
                "bits_sha256": sha256(bits.encode("ascii")),
            }
        )
    )
    capture = tmp_path / "capture"
    emit_capture(path, capture, blind=True)
    fixture, digest = load_fixture(path)
    with pytest.raises(InputError, match="no complete SYNC.*BSCH CRC"):
        recover(capture, fixture, digest)
