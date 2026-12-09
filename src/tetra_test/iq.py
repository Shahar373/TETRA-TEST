"""Bounded offline π/4-DQPSK conformance and approved laboratory replay."""

import shutil
from dataclasses import dataclass
from math import gcd, isfinite
from pathlib import Path

from .bsch import decode_bsch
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
PROCESSING_RATE = SYMBOL_RATE * 8
MAX_INPUT_RATE = 2_400_000
MAX_RESAMPLE_FACTOR = 2_000
MAX_SAMPLES = 2_400_000
MAX_LEADING_SYMBOLS = 8_192
BURST_BITS = 510
SYNC_OFFSET = 214
SYNC_BITS = "11000001100111001110100111000001100111"
BOUNDARY_BITS = "1011011100000110101101"


@dataclass(frozen=True)
class IQRecovery:
    bits: str
    evidence: dict
    numpy_version: str
    scipy_version: str | None = None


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


def _resample(samples, source_rate, target_rate):
    if not all(
        type(rate) is int and SYMBOL_RATE * 4 <= rate <= MAX_INPUT_RATE
        for rate in (source_rate, target_rate)
    ):
        raise InputError("IQ rate must be between 72000 and 2400000 samples/s")
    divisor = gcd(source_rate, target_rate)
    up, down = target_rate // divisor, source_rate // divisor
    if max(up, down) > MAX_RESAMPLE_FACTOR:
        raise InputError(
            "IQ sample rates give a resampling ratio outside the supported factor bound"
        )
    if (len(samples) * up + down - 1) // down > MAX_SAMPLES:
        raise InputError("resampled IQ capture exceeds the supported sample count")
    if up == down:
        return samples, None
    try:
        import scipy
        from scipy.signal import resample_poly
    except ImportError as exc:
        raise InputError(
            "rational IQ resampling requires the tetra-test[iq] dependencies"
        ) from exc
    return resample_poly(samples, up, down), scipy.__version__


def synthesize(
    path,
    output,
    *,
    sps,
    sample_offset,
    frequency_hz,
    snr_db,
    seed,
    blind=False,
    leading_symbols=0,
    sample_rate_hz=None,
):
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

    if (
        type(leading_symbols) is not int
        or not 0 <= leading_symbols <= MAX_LEADING_SYMBOLS
    ):
        raise InputError(
            f"leading symbol count must be within 0..{MAX_LEADING_SYMBOLS}"
        )
    rate = SYMBOL_RATE * sps
    output_rate = rate if sample_rate_hz is None else sample_rate_hz
    if not blind and (leading_symbols or output_rate != rate):
        raise InputError(
            "lead-in symbols and rate conversion require blind SYNC acquisition"
        )
    if blind and (
        bits[SYNC_OFFSET : SYNC_OFFSET + len(SYNC_BITS)] != SYNC_BITS
        or bits[:12] != BOUNDARY_BITS[10:]
        or bits[500:510] != BOUNDARY_BITS[:10]
    ):
        raise InputError(
            "blind synthesis requires a Type 5 fixture starting with a complete SYNC burst"
        )
    if leading_symbols:
        lead_rng = np.random.default_rng(seed ^ 0x6C8E9CF5)
        lead = "".join(map(str, lead_rng.integers(0, 2, size=2 * leading_symbols)))
        bits = lead + bits
    window = GUARD_SYMBOLS * sps
    first = window + sample_offset
    positions = first + sps * np.arange(len(bits) // 2 + 1)
    count = int(window + sps + (len(bits) // 2) * sps + GUARD_SYMBOLS * sps)
    impulses = np.zeros(count, dtype=np.complex128)
    impulses[positions] = _symbols(bits)
    samples = np.convolve(impulses, _rrc(sps), mode="same")
    samples *= np.exp(1j * (0.47 + 2 * np.pi * frequency_hz / rate * np.arange(count)))
    rng = np.random.default_rng(seed)
    noise_sigma = np.sqrt(0.5 * 10 ** (-snr_db / 10))
    samples += noise_sigma * (
        rng.standard_normal(count) + 1j * rng.standard_normal(count)
    )
    samples, _ = _resample(samples, rate, output_rate)
    data = samples.astype("<c8").tobytes()
    timing = {"acquisition": "sync"} if blind else {"reference_window_start": window}
    manifest = validate(
        "iq-capture",
        {
            "schema_version": 1,
            "scope": "synthetic",
            "profile": PROFILE,
            "encoding": "cf32le",
            "fixture_sha256": fixture_hash,
            "samples_sha256": sha256(data),
            "sample_count": len(samples),
            "sample_rate_hz": output_rate,
            **timing,
            "bit_count": fixture["bit_length"],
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


def _differential(symbols):
    np = _numpy()
    result = symbols[1:] * np.conj(symbols[:-1])
    weights = np.abs(result)
    unit = np.divide(result, weights, out=np.zeros_like(result), where=weights != 0)
    return unit, weights


def _slice_bits(unit, frequency):
    np = _numpy()
    phase = np.angle(unit * np.exp(-1j * frequency))
    decision = np.rint((phase - np.pi / 4) / (np.pi / 2)).astype(np.int64) % 4
    # Decision index 2 represents +5π/4 == -3π/4.
    dibits = ("00", "01", "11", "10")
    return "".join(dibits[index] for index in decision)


def _find_sync(samples, sps, bit_count, *, near=None):
    """Find the earliest clean SYNC with training, boundaries and independent BSCH CRC."""
    np = _numpy()
    training, _ = _differential(_symbols(SYNC_BITS))
    candidates = []
    guard = FILTER_HALF_SPAN * sps
    required = max(bit_count or 0, BURST_BITS) // 2
    for phase in range(sps):
        unit, _ = _differential(samples[phase::sps])
        if len(unit) < len(training):
            continue
        correlation = np.correlate(unit, training, "valid") / len(training)
        for index in np.flatnonzero(np.abs(correlation) >= 0.76):
            start = int(index) - SYNC_OFFSET // 2
            first = phase + start * sps
            if first < guard or first + required * sps + guard >= len(samples):
                continue
            if near is not None and abs(first - near) >= sps:
                continue
            peak = correlation[index]
            candidates.append(
                (first, float(abs(peak)), float(np.angle(peak)), start, unit)
            )

    candidates.sort(key=lambda item: item[0])
    cursor = 0
    while cursor < len(candidates):
        earliest = candidates[cursor][0]
        end = cursor + 1
        while end < len(candidates) and candidates[end][0] < earliest + sps:
            end += 1
        for first, score, angle, start, unit in sorted(
            candidates[cursor:end], key=lambda item: item[1], reverse=True
        ):
            bits = _slice_bits(unit[start : start + BURST_BITS // 2], angle)
            if (
                bits[:12] == BOUNDARY_BITS[10:]
                and bits[500:510] == BOUNDARY_BITS[:10]
                and bits[SYNC_OFFSET : SYNC_OFFSET + len(SYNC_BITS)] == SYNC_BITS
                and decode_bsch(bits[94:214])["validation"] == "pass"
            ):
                return first, score, angle
        cursor = end
    raise InputError("no complete SYNC burst confirmed by training and BSCH CRC")


def _select_clock(samples, first_window, sps, symbol_count):
    np = _numpy()
    best = None
    for first in range(first_window, first_window + sps):
        symbols = samples[first : first + sps * symbol_count : sps]
        unit, weights = _differential(symbols)
        if not np.any(weights):
            continue
        moment = -np.sum(weights * unit**4) / np.sum(weights)
        score = float(abs(moment) * np.mean(weights))
        if best is None or score > best[0]:
            best = score, first, float(abs(moment)), float(np.angle(moment) / 4), unit
    if best is None:
        raise InputError("IQ capture has no differential symbol energy")
    return best


def _demodulate(data, manifest):
    np = _numpy()
    if not data or len(data) % 8:
        raise InputError("cf32le input must contain complete I/Q sample pairs")
    samples = np.frombuffer(data, dtype="<c8").astype(np.complex128)
    if not np.all(np.isfinite(samples)):
        raise InputError("IQ samples must be finite")
    scale = float(np.max(np.abs(samples)))
    if scale == 0:
        raise InputError("IQ capture has no signal energy")
    samples /= scale
    rate = manifest["sample_rate_hz"]
    blind = manifest.get("acquisition") == "sync"
    native_rates = {SYMBOL_RATE * value for value in SAMPLES_PER_SYMBOL}
    if not blind and rate not in native_rates:
        raise InputError(
            "capture at a non-native sample rate requires blind acquisition"
        )
    processing_rate = rate if rate in native_rates else PROCESSING_RATE
    samples, scipy_version = _resample(samples, rate, processing_rate)
    sps = processing_rate // SYMBOL_RATE
    window = manifest.get("reference_window_start")
    bit_count = manifest.get("bit_count")
    taps = _rrc(sps)
    if len(samples) < len(taps):
        raise InputError("IQ capture is too short for the matched filter")
    filtered = np.convolve(samples, taps, mode="same")
    if blind:
        timing, _, coarse = _find_sync(filtered, sps, bit_count)
    else:
        count = bit_count // 2 + 1
        tail = (FILTER_HALF_SPAN + count) * sps
        if window < FILTER_HALF_SPAN * sps or window + tail > len(samples):
            raise InputError(
                "IQ capture does not cover the declared symbol window and filter margins"
            )
        _, _, _, coarse, _ = _select_clock(filtered, window, sps, count)
    corrected = samples * np.exp(-1j * coarse / sps * np.arange(len(samples)))
    matched = np.convolve(corrected, taps, mode="same")
    if blind:
        timing, score, fine = _find_sync(matched, sps, bit_count, near=timing)
        if bit_count is None:
            capacity = (len(matched) - 1 - timing - FILTER_HALF_SPAN * sps) // sps * 2
            bit_count = min(capacity // BURST_BITS, manifest["max_bursts"]) * BURST_BITS
        symbols = matched[timing : timing + (bit_count // 2 + 1) * sps : sps]
        differential, weights = _differential(symbols)
        coherence = float(abs(np.sum(weights * differential**4) / np.sum(weights)))
    else:
        _, timing, coherence, fine, differential = _select_clock(
            matched, window, sps, count
        )
        score = None
    if coherence < 0.45:
        raise InputError("IQ capture has insufficient π/4-DQPSK differential coherence")
    bits = _slice_bits(differential, fine)
    evidence = {
        "acquisition": "sync" if blind else "window",
        "processing_sample_rate_hz": processing_rate,
        "processing_reference_sample": timing,
        "reference_sample": round(timing * rate / processing_rate),
        "estimated_frequency_hz": round((coarse + fine) * SYMBOL_RATE / (2 * np.pi), 6),
        "coherence": round(coherence, 8),
        "bit_count": len(bits),
    }
    if score is not None:
        evidence["sync_score"] = round(score, 8)
    return IQRecovery(bits, evidence, np.__version__, scipy_version)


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

    recovered = _demodulate(data, manifest)
    bits = recovered.bits
    mismatches = [
        index
        for index, (a, b) in enumerate(zip(bits, reference, strict=True))
        if a != b
    ]
    evidence = {
        **recovered.evidence,
        "profile": PROFILE,
        "scope": "synthetic",
        "samples_sha256": manifest["samples_sha256"],
        "manifest_sha256": sha256(raw_manifest),
        "reference_bits_sha256": fixture["bits_sha256"],
        "sample_count": manifest["sample_count"],
        "sample_rate_hz": manifest["sample_rate_hz"],
        "mismatched_bits": len(mismatches),
        "first_mismatch": mismatches[0] if mismatches else None,
    }
    return IQRecovery(bits, evidence, recovered.numpy_version, recovered.scipy_version)


def recover_lab(path, *, sample_rate_hz, max_bursts, approved_plaintext):
    """Recover complete burst slots from an explicitly approved laboratory capture."""
    if not approved_plaintext:
        raise InputError("lab replay requires an approved plaintext lab capture")
    if type(max_bursts) is not int or not 1 <= max_bursts <= MAX_BITS // BURST_BITS:
        raise InputError(f"max bursts must be within 1..{MAX_BITS // BURST_BITS}")
    data = read_limited(path, MAX_SAMPLES * 8)
    recovered = _demodulate(
        data,
        {
            "sample_rate_hz": sample_rate_hz,
            "acquisition": "sync",
            "max_bursts": max_bursts,
        },
    )
    return IQRecovery(
        recovered.bits,
        {
            **recovered.evidence,
            "profile": PROFILE,
            "scope": "lab-plaintext",
            "samples_sha256": sha256(data),
            "manifest_sha256": None,
            "reference_bits_sha256": None,
            "sample_count": len(data) // 8,
            "sample_rate_hz": sample_rate_hz,
            "mismatched_bits": None,
            "first_mismatch": None,
            "max_bursts": max_bursts,
        },
        recovered.numpy_version,
        recovered.scipy_version,
    )
