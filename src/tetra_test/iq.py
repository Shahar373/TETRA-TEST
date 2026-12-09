"""Bounded π/4-DQPSK IQ conformance for synthetic TETRA Type 5 fixtures."""

import shutil
from dataclasses import dataclass
from math import isfinite
from pathlib import Path

from .core import (
    MAX_BITS,
    InputError,
    canonical,
    load_fixture,
    read_limited,
    sha256,
    strict_json,
    validate,
)

SYMBOL_RATE = 18_000
SAMPLES_PER_SYMBOL = (4, 8, 16)
ROLL_OFF = 0.35
FILTER_HALF_SPAN = 6
GUARD_SYMBOLS = 8
PROFILE = "tetra-pi4-dqpsk-rrc/v1"
MAX_SAMPLES = (MAX_BITS // 2 + 2 * GUARD_SYMBOLS + 1) * max(SAMPLES_PER_SYMBOL)


@dataclass(frozen=True)
class IQRecovery:
    bits: str
    evidence: dict
    numpy_version: str


def _numpy():
    try:
        import numpy
    except ImportError as exc:
        raise InputError(
            "IQ conformance requires the tetra-test[iq] dependency"
        ) from exc
    return numpy


def _fixture_bits(fixture):
    if fixture["scope"] != "synthetic" or fixture["format"] != "dl-continuous-type5":
        raise InputError(
            "IQ conformance requires a synthetic continuous downlink Type 5 fixture"
        )
    bits = fixture["bits"]
    if len(bits) % 2:
        raise InputError("π/4-DQPSK requires complete dibits")
    return bits


def _rrc(sps):
    # Symmetric finite approximation of the ETSI §5.5 square-root raised-cosine pulse.
    np = _numpy()
    span = FILTER_HALF_SPAN * sps
    time = np.arange(-span, span + 1, dtype=np.float64) / sps
    zero = time == 0
    edge = np.isclose(np.abs(time), 1 / (4 * ROLL_OFF), atol=1e-12, rtol=0)
    regular = ~(zero | edge)
    t = time[regular]
    pulse = np.empty_like(time)
    pulse[regular] = (
        np.sin(np.pi * t * (1 - ROLL_OFF))
        + 4 * ROLL_OFF * t * np.cos(np.pi * t * (1 + ROLL_OFF))
    ) / (np.pi * t * (1 - (4 * ROLL_OFF * t) ** 2))
    pulse[zero] = 1 - ROLL_OFF + 4 * ROLL_OFF / np.pi
    pulse[edge] = (ROLL_OFF / np.sqrt(2)) * (
        (1 + 2 / np.pi) * np.sin(np.pi / (4 * ROLL_OFF))
        + (1 - 2 / np.pi) * np.cos(np.pi / (4 * ROLL_OFF))
    )
    return pulse / np.linalg.norm(pulse)


def _symbols(bits):
    # EN 300 392-2 V3.8.1 table 5.1 in index order 00, 01, 10, 11.
    np = _numpy()
    values = np.frombuffer(bits.encode("ascii"), dtype=np.uint8).astype(np.int16) - 48
    dibits = 2 * values[::2] + values[1::2]
    steps = np.array((1, 3, -1, -3), dtype=np.int64)[dibits]
    changes = np.r_[0, np.cumsum(steps) % 8]
    return np.exp(0.25j * np.pi * changes)


def synthesize(path, output, *, sps, sample_offset, frequency_hz, snr_db, seed):
    fixture, fixture_hash = load_fixture(path)
    bits = _fixture_bits(fixture)
    if not isfinite(frequency_hz) or not isfinite(snr_db):
        raise InputError("frequency offset and SNR must be finite")
    np = _numpy()
    impairment = validate(
        "iq-impairment",
        {
            "sample_offset": sample_offset,
            "frequency_offset_hz": frequency_hz,
            "snr_db": snr_db,
            "seed": seed,
        },
    )
    if sps not in SAMPLES_PER_SYMBOL or not 0 <= sample_offset < sps:
        raise InputError("sample offset must be within one symbol at a supported rate")

    window = GUARD_SYMBOLS * sps
    first = window + sample_offset
    positions = first + sps * np.arange(len(bits) // 2 + 1)
    count = int(window + sps + (len(bits) // 2) * sps + GUARD_SYMBOLS * sps)
    impulses = np.zeros(count, dtype=np.complex128)
    impulses[positions] = _symbols(bits)
    samples = np.convolve(impulses, _rrc(sps), mode="same")
    rate = SYMBOL_RATE * sps
    samples *= np.exp(1j * (0.47 + 2 * np.pi * frequency_hz / rate * np.arange(count)))
    rng = np.random.default_rng(seed)
    noise_sigma = np.sqrt(0.5 * 10 ** (-snr_db / 10))
    samples += noise_sigma * (
        rng.standard_normal(count) + 1j * rng.standard_normal(count)
    )
    data = samples.astype("<c8").tobytes()
    manifest = validate(
        "iq-capture",
        {
            "schema_version": 1,
            "scope": "synthetic",
            "profile": PROFILE,
            "encoding": "cf32le",
            "fixture_sha256": fixture_hash,
            "samples_sha256": sha256(data),
            "sample_count": count,
            "sample_rate_hz": rate,
            "reference_window_start": window,
            "bit_count": len(bits),
            "impairments": impairment,
        },
    )
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    try:
        (output / "signal.cf32").write_bytes(data)
        (output / "iq.json").write_bytes(canonical(manifest))
    except BaseException:
        shutil.rmtree(output)
        raise
    return manifest


def _select_clock(samples, first_window, sps, symbol_count):
    np = _numpy()
    best = None
    for first in range(first_window, first_window + sps):
        symbols = samples[first : first + sps * symbol_count : sps]
        differential = symbols[1:] * np.conj(symbols[:-1])
        weights = np.abs(differential)
        if not np.any(weights):
            continue
        unit = np.divide(
            differential, weights, out=np.zeros_like(differential), where=weights != 0
        )
        moment = -np.sum(weights * unit**4) / np.sum(weights)
        score = float(abs(moment) * np.mean(weights))
        if best is None or score > best[0]:
            best = score, first, float(abs(moment)), float(np.angle(moment) / 4), unit
    if best is None:
        raise InputError("IQ capture has no differential symbol energy")
    return best


def _demodulate(data, manifest):
    np = _numpy()
    samples = np.frombuffer(data, dtype="<c8").astype(np.complex128)
    if not np.all(np.isfinite(samples)):
        raise InputError("IQ samples must be finite")
    scale = float(np.max(np.abs(samples)))
    if scale == 0:
        raise InputError("IQ capture has no signal energy")
    samples /= scale
    sps = manifest["sample_rate_hz"] // SYMBOL_RATE
    window = manifest["reference_window_start"]
    count = manifest["bit_count"] // 2 + 1
    tail = (FILTER_HALF_SPAN + count) * sps
    if window < FILTER_HALF_SPAN * sps or window + tail > len(samples):
        raise InputError(
            "IQ capture does not cover the declared symbol window and filter margins"
        )

    taps = _rrc(sps)
    filtered = np.convolve(samples, taps, mode="same")
    _, _, _, coarse, _ = _select_clock(filtered, window, sps, count)
    corrected = samples * np.exp(-1j * coarse / sps * np.arange(len(samples)))
    matched = np.convolve(corrected, taps, mode="same")
    _, timing, coherence, fine, differential = _select_clock(
        matched, window, sps, count
    )
    if coherence < 0.45:
        raise InputError("IQ capture has insufficient π/4-DQPSK differential coherence")

    phase = np.angle(differential * np.exp(-1j * fine))
    decision = np.rint((phase - np.pi / 4) / (np.pi / 2)).astype(np.int64) % 4
    # Decision index 2 represents +5π/4 == -3π/4.
    dibits = ("00", "01", "11", "10")
    bits = "".join(dibits[index] for index in decision)
    return bits, timing, (coarse + fine) * SYMBOL_RATE / (2 * np.pi), coherence


def recover(capture, fixture, fixture_hash):
    reference = _fixture_bits(fixture)
    folder = Path(capture)
    raw_manifest = read_limited(folder / "iq.json", 8192)
    manifest = validate("iq-capture", strict_json(raw_manifest))
    if manifest["fixture_sha256"] != fixture_hash or manifest["bit_count"] != len(
        reference
    ):
        raise InputError("IQ capture is bound to a different Type 5 fixture")
    data = read_limited(folder / "signal.cf32", MAX_SAMPLES * 8)
    if len(data) != manifest["sample_count"] * 8:
        raise InputError("IQ byte count disagrees with the capture manifest")
    if sha256(data) != manifest["samples_sha256"]:
        raise InputError("IQ sample SHA-256 disagrees with the capture manifest")

    bits, timing, estimated_hz, coherence = _demodulate(data, manifest)
    mismatches = [
        index
        for index, (a, b) in enumerate(zip(bits, reference, strict=True))
        if a != b
    ]
    evidence = {
        "profile": PROFILE,
        "samples_sha256": manifest["samples_sha256"],
        "manifest_sha256": sha256(raw_manifest),
        "reference_bits_sha256": fixture["bits_sha256"],
        "sample_count": manifest["sample_count"],
        "sample_rate_hz": manifest["sample_rate_hz"],
        "reference_sample": timing,
        "estimated_frequency_hz": round(estimated_hz, 6),
        "coherence": round(coherence, 8),
        "bit_count": len(bits),
        "mismatched_bits": len(mismatches),
        "first_mismatch": mismatches[0] if mismatches else None,
    }
    return IQRecovery(bits, evidence, _numpy().__version__)
