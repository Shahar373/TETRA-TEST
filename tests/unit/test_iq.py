from pathlib import Path

import pytest

from tetra_test.core import InputError, canonical, load_fixture, sha256, strict_json
from tetra_test.iq import SYMBOL_RATE, _symbols, recover, synthesize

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
