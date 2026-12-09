"""Offline harness for approved ETSI ACELP fixtures and local PCM output."""
from collections import Counter
import hashlib
from io import BytesIO
from pathlib import Path, PurePosixPath
import struct
import subprocess
import sys
import tempfile
import wave
import zipfile

CODEC_SHA256 = "06fa7611fc92d46a2c0fb173aa3e007dc80a0c3f03b94eb8ed181c9b7e5f3034"
VECTORS_SHA256 = "f88acd1c2ed5c2edc1248207389638948efd2c90e007f2a2748b0f656f529c97"
FRAME = struct.Struct("<138H")
RATE = 8000
SAMPLES_PER_FRAME = 240


def serial_metrics(data):
    if len(data) % FRAME.size:
        raise ValueError("partial ACELP serial record")
    flags = Counter()
    for words in FRAME.iter_unpack(data):
        if any(word > 1 for word in words):
            raise ValueError("ACELP serial records are 138 16-bit words with values 0 or 1")
        flags[words[0]] += 1
    frames = flags[0] + flags[1]
    samples = frames * SAMPLES_PER_FRAME
    return {"speech_frames": frames, "invalid_frames_bfi": flags[1],
            "expected_samples": samples, "duration_seconds": samples / RATE}


def write_wav(pcm, path):
    if len(pcm) % 2:
        raise ValueError("PCM samples require complete 16-bit words")
    with wave.open(str(path), "wb") as handle:
        handle.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        handle.writeframes(pcm)


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _verified_zip(path, expected):
    data = Path(path).read_bytes()
    if _sha(data) != expected:
        raise ValueError("ETSI archive SHA-256 mismatch: " + Path(path).name)
    return zipfile.ZipFile(BytesIO(data))


def _unpack(archive, source_prefix, dest):
    prefix = source_prefix.lower() + "/"
    for entry in archive.infolist():
        if entry.is_dir() or not entry.filename.lower().startswith(prefix):
            continue
        name = PurePosixPath(entry.filename.lower()).name
        if name in (".", "..") or "\\" in name:
            raise ValueError("invalid archive member")
        (dest / name).write_bytes(archive.read(entry))


def _run(command, work):
    result = subprocess.run(command, cwd=work, capture_output=True, timeout=120)
    if result.returncode:
        raise ValueError(f'{command[0]} exited {result.returncode}: '
                         + result.stderr.decode("utf-8", errors="replace")[-1000:])


def _compare(actual, expected):
    lhs, rhs = actual.read_bytes(), expected.read_bytes()
    return {"passed": lhs == rhs, "actual_bytes": len(lhs), "expected_bytes": len(rhs),
            "actual_sha256": _sha(lhs), "expected_sha256": _sha(rhs)}


def _build(work, compiler, selected=None):
    for header in ("source.h", "channel.h"):
        path = work / header
        content = path.read_text(encoding="latin-1")
        if content.count("typedef long  Word32;") != 1:
            raise ValueError("unexpected ETSI Word32 declaration")
        path.write_text(content.replace("typedef long  Word32;", "typedef int   Word32;"),
                        encoding="latin-1")
    compiler_flags = [compiler, "-std=gnu89", "-O2", "-fwrapv", "-fno-builtin", "-I."]
    source_libs = ["sub_sc_d.c", "sub_dsp.c", "fbas_tet.c", "fexp_tet.c", "fmat_tet.c", "tetra_op.c"]
    builds = {
        "sdecoder": ["sdecoder.c", "sdec_tet.c", *source_libs],
        "scoder": ["scoder.c", "scod_tet.c", *source_libs],
        "cdecoder": ["cdecoder.c", "cdec_tet.c", "sub_cd.c", "tetra_op.c"],
        "ccoder": ["ccoder.c", "ccod_tet.c", "sub_cc.c", "tetra_op.c"],
        "fromansi": ["fromansi.c", "sub_cd.c", "tetra_op.c"],
    }
    for name in selected or builds:
        _run([*compiler_flags, *builds[name], "-o", name], work)


def _check_host():
    if sys.byteorder != "little" or struct.calcsize("@i") != 4 or struct.calcsize("@h") != 2:
        raise ValueError("tested codec adapter requires little-endian 16-bit short / 32-bit int")


def decode_serial(codec_path, serial_path, wav_path, *, protection, compiler="cc"):
    if protection != "plaintext_lab":
        raise ValueError("voice decode requires explicit plaintext_lab provenance")
    _check_host()
    serial = Path(serial_path).read_bytes()
    metrics = serial_metrics(serial)
    if not metrics["speech_frames"]:
        raise ValueError("voice fixture contains no source frames")
    with tempfile.TemporaryDirectory(prefix="tetra-etsi-voice-") as temp:
        work = Path(temp)
        with _verified_zip(codec_path, CODEC_SHA256) as codec:
            _unpack(codec, "c-code", work)
        _build(work, compiler, ("sdecoder",))
        (work / "fixture.138").write_bytes(serial)
        _run(("./sdecoder", "fixture.138", "fixture.pcm"), work)
        pcm = (work / "fixture.pcm").read_bytes()
        metrics["output_samples"] = len(pcm) // 2
        if len(pcm) != 2 * metrics["expected_samples"]:
            raise ValueError("codec output length disagrees with expected sample count")
        write_wav(pcm, wav_path)
        return {**metrics, "pcm_sha256": _sha(pcm), "sample_rate": RATE}


def conformance(codec_path, vectors_path, *, compiler="cc", wav_path=None):
    _check_host()
    resolved_wav = Path(wav_path).resolve() if wav_path else None
    with tempfile.TemporaryDirectory(prefix="tetra-etsi-voice-") as temp:
        work = Path(temp)
        with _verified_zip(codec_path, CODEC_SHA256) as codec:
            _unpack(codec, "c-code", work)
        with _verified_zip(vectors_path, VECTORS_SHA256) as vectors:
            with zipfile.ZipFile(BytesIO(vectors.read("ORIGNL.ZIP"))) as acelp:
                _unpack(acelp, "orignl", work)
        converter = work / "fromansi.c"
        converter.write_bytes(converter.read_bytes().rstrip(b"\x1a\r\n") + b"\n")
        _build(work, compiler)
        commands = (
            ("./fromansi", "seq1_an.in", "input.type4"),
            ("./cdecoder", "seq1_an.in", "decoded.138"),
            ("./sdecoder", "decoded.138", "decoded.pcm"),
            ("./scoder", "decoded.pcm", "encoded.138", "local.pcm"),
            ("./ccoder", "encoded.138", "encoded.an"),
            ("./fromansi", "encoded.an", "output.type4"),
            ("./cdecoder", "seq2_an.hom", "hom.138"),
            ("./sdecoder", "hom.138", "hom.pcm"),
        )
        for command in commands:
            _run(command, work)
        pairs = {
            "annex_b_input_format_equivalence": ("input.type4", "seq1_72.in"),
            "annex_c_channel_decoded": ("decoded.138", "te1_46.chd"),
            "annex_c_pcm": ("decoded.pcm", "te2_128.pcm"),
            "annex_c_speech_encoded": ("encoded.138", "te3_46.spe"),
            "annex_b_offline_type4_loopback": ("output.type4", "seq4_72.out"),
        }
        comparisons = {name: _compare(work / actual, work / expected)
                       for name, (actual, expected) in pairs.items()}
        metrics = serial_metrics((work / "decoded.138").read_bytes())
        pcm = (work / "decoded.pcm").read_bytes()
        metrics["output_samples"] = len(pcm) // 2
        if resolved_wav:
            write_wav(pcm, resolved_wav)
        return {"passed": all(item["passed"] for item in comparisons.values())
                          and metrics["output_samples"] == metrics["expected_samples"],
                "scope": "offline ACELP reference codec, codec initialized by each executable",
                "codec_archive_sha256": CODEC_SHA256, "vectors_archive_sha256": VECTORS_SHA256,
                "official_rf_conformance": "not_run", "metrics": metrics,
                "comparisons": comparisons,
                "homing_diagnostic": {"scope": "standalone raw file comparison, separate processes",
                                      **_compare(work / "hom.pcm", work / "seq3_128.hom")}}
