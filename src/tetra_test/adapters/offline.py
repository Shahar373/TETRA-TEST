"""Process adapters for the pinned downlink decoder executables."""

import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from importlib.resources import files
from pathlib import Path
from tempfile import TemporaryDirectory

from ..core import InputError, read_limited, sha256, strict_json
from .block_trace import attach_coordinates, read_trace

PINS = json.loads(files("tetra_test").joinpath("upstreams.json").read_text())
MAX_LOG_BYTES = 4_194_304
MAX_BINARY_BYTES = 32_000_000
OSMO_TYPE1 = re.compile(r"^SB2\s+.*?type1:\s*([01]{124})\s*$")
OSMO_SYSINFO = re.compile(r"^BNCH SYSINFO \(DL (\d+) Hz, UL (\d+) Hz\), (.*)$")
KIT_SYSINFO = re.compile(
    r"^DEBUG\s+::mac_pdu_process_sysinfo\s+- pdu = ([01]{124})\s*$"
)


@dataclass
class Execution:
    decoder: str
    revision: str | None
    status: str = "unavailable"
    binary_sha256: str | None = None
    returncode: int | None = None
    detail: str | None = None
    outputs: dict = field(default_factory=dict)
    observations: list = field(default_factory=list)
    blocks: list = field(default_factory=list)

    def manifest(self):
        return {
            key: value
            for key, value in vars(self).items()
            if key not in {"observations", "blocks"}
        }


def find_executable(decoder, build_root):
    pin = PINS[decoder]
    root = Path(build_root).resolve()
    binary = root / pin["executable"]
    stamp = root / pin["source_dir"] / "build-attestation.json"
    if not binary.is_file() or not os.access(binary, os.X_OK) or not stamp.is_file():
        return None, None, "pinned executable or build attestation missing"
    try:
        metadata = strict_json(read_limited(stamp, 4096))
        digest = sha256(read_limited(binary, MAX_BINARY_BYTES))
    except (OSError, InputError) as exc:
        return None, None, f"cannot verify executable: {exc}"
    stock = {"decoder": decoder, "revision": pin["revision"], "binary_sha256": digest}
    traced = {**stock, "trace_patch_sha256": pin["trace_patch_sha256"]}
    if metadata != stock and metadata != traced:
        return (
            None,
            None,
            "build attestation differs from executable or pinned revision",
        )
    if shutil.which("prlimit") is None:
        return None, None, "Linux prlimit is required for bounded decoder execution"
    return binary, digest, None


def parse_osmo(stdout):
    pending = None
    crc_ok = False
    observations = []
    for number, line in enumerate(stdout.splitlines(), start=1):
        if line.startswith("CRC COMP:"):
            pending = None
            crc_ok = line.endswith(" OK")
        match = OSMO_TYPE1.fullmatch(line)
        if crc_ok and match and match[1].startswith("1000"):
            pending = (number, match[1], line)
        info = OSMO_SYSINFO.fullmatch(line)
        if pending is not None and info:
            source_line, bits, type1_line = pending
            observations.append(
                {
                    "bits": bits,
                    "crc_evidence": "upstream-reported",
                    "lines": [source_line, number],
                    "detail": {
                        "type1_line": type1_line,
                        "sysinfo_line": line,
                        "reported_dl_hz": int(info[1]),
                        "reported_ul_hz": int(info[2]),
                    },
                }
            )
            pending = None
    return observations


def parse_kit(stdout):
    observations = []
    for number, line in enumerate(stdout.splitlines(), start=1):
        match = KIT_SYSINFO.fullmatch(line)
        if match and match[1].startswith("1000"):
            observations.append(
                {
                    "bits": match[1],
                    "crc_evidence": "upstream-gated-output",
                    "lines": [number],
                    "detail": {"sysinfo_line": line},
                }
            )
    return observations


def sanitized(text):
    text = re.sub(
        r"(?im)^(Output socket )0x[0-9a-f]+( on port )\d+$",
        r"\g<1><fd>\g<2><port>",
        text,
    )
    text = re.sub(
        r"(?im)^(Input from file 'input.bits' )0x[0-9a-f]+$", r"\g<1><fd>", text
    )
    return text


def run_decoder(decoder, fixture, build_root, timeout):
    revision = PINS[decoder]["revision"]
    result = Execution(decoder, revision)
    binary, result.binary_sha256, result.detail = find_executable(decoder, build_root)
    if binary is None:
        return result
    osmo = decoder == "osmo-tetra"
    command = (
        [str(binary), "input.bits"]
        if osmo
        else [
            str(binary),
            "-i",
            "input.bits",
            "-d",
            "3",
            "-t",
            "0",
        ]
    )
    with TemporaryDirectory(prefix="tetra-test-") as workdir:
        local = Path(workdir)
        local.joinpath("input.bits").write_bytes(
            bytes(int(bit) for bit in fixture["bits"])
        )
        with (
            local.joinpath("stdout").open("wb") as stdout,
            local.joinpath("stderr").open("wb") as stderr,
        ):
            try:
                proc = subprocess.run(
                    ["prlimit", f"--fsize={MAX_LOG_BYTES}", "--core=0", "--", *command],
                    cwd=local,
                    env={**os.environ, "LC_ALL": "C", "TZ": "UTC"},
                    stdin=subprocess.DEVNULL,
                    stdout=stdout,
                    stderr=stderr,
                    timeout=timeout,
                    check=False,
                )
                result.returncode = proc.returncode
                result.status = "completed" if proc.returncode == 0 else "error"
                if proc.returncode != 0:
                    result.detail = f"decoder exited with status {proc.returncode}"
            except subprocess.TimeoutExpired:
                result.status, result.detail = "error", "decoder timed out"
            except OSError as exc:
                result.status, result.detail = (
                    "error",
                    f"could not start decoder: {exc.strerror}",
                )
        for name in ("stdout", "stderr"):
            raw = read_limited(local / name, MAX_LOG_BYTES)
            result.outputs[name] = sanitized(raw.decode("utf-8", errors="replace"))
        if result.status == "completed":
            parser = parse_osmo if osmo else parse_kit
            stdout_text = result.outputs["stdout"]
            try:
                trace = read_trace(stdout_text, len(fixture["bits"]), decoder)
            except InputError as exc:
                result.status, result.detail = "error", str(exc)
                return result
            result.blocks = [event for event, end in trace]
            result.observations = parser(stdout_text)
            attach_coordinates(result.observations, trace)
            if not result.observations:
                result.detail = "no CRC-accepted SYSINFO event found"
    return result
