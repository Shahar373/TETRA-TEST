"""Deterministic execution, provenance, and safe result publication."""

import importlib.metadata
import os
import platform
import shutil
import subprocess
from pathlib import Path

from . import __version__
from .adapters.offline import PINS, Execution, find_executable, run_decoder
from .analysis import compare_payloads, finding, payload_coordinate
from .block_evidence import block_golden_check, prepare_evidence
from .bsch_evidence import prepare_bsch
from .core import (
    InputError,
    canonical,
    load_fixture,
    read_limited,
    sha256,
    strict_json,
    validate,
)
from .protocol import SYSINFO_SPEC, parse_mac, verify_mac_crc
from .track_b import TRACK_B_REVISION, interpret_clear_llc

REPO = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = {"decoder_timeout_seconds": 15}
DECODERS = {
    "reference": ("reference",),
    "osmo-tetra": ("osmo-tetra",),
    "tetra-kit": ("tetra-kit",),
    "differential": ("osmo-tetra", "tetra-kit"),
}


def application_version():
    worktree = REPO
    if not (worktree / ".git").exists():
        return None, None
    try:
        revision = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=worktree,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        status = subprocess.check_output(
            ["git", "status", "--porcelain", "--ignore-submodules=untracked"],
            cwd=worktree,
        )
        return revision, bool(status)
    except (OSError, subprocess.CalledProcessError):
        return None, None


def record(
    fixture,
    digest,
    run_id,
    execution,
    sequence,
    *,
    bits=None,
    stage=None,
    status=None,
    crc="unknown",
    evidence=None,
    upstream=None,
    lines=(),
):
    stage = stage or fixture["format"]
    parsed = None
    if bits is not None:
        parsed = (
            interpret_clear_llc(bits, fixture["scope"])
            if stage == "llc-pdu"
            else parse_mac(bits, crc)
        )
    warnings = list(parsed.get("warnings", ())) if parsed else []
    # The independent interpreter can verify the residue only with the included Type 2 CRC.
    if parsed and stage != "llc-pdu" and evidence != "independent-registered-residue":
        parsed["verified"] = False
    if execution.detail:
        warnings.append(execution.detail)
    result = {
        "schema_version": 1,
        "run_id": run_id,
        "fixture_id": fixture["fixture_id"],
        "decoder": execution.decoder,
        "decoder_revision": execution.revision,
        "sequence": sequence,
        "stage": stage if stage != "dl-continuous-type5" else "input",
        "bit_length": len(bits)
        if bits is not None
        else (fixture["bit_length"] if status == "opaque" else None),
        "bits": bits,
        "layer": ("LLC" if stage == "llc-pdu" else "MAC") if parsed else None,
        "message_type": parsed["message_type"] if parsed else None,
        "crc_status": crc,
        "crc_evidence": evidence,
        "parser_status": status or parsed["status"],
        "warnings": warnings,
        "interpretation": parsed,
        "upstream": upstream,
        "provenance": {
            "fixture_sha256": digest,
            "bits_sha256": fixture["bits_sha256"],
            "input_format": fixture["format"],
            "scope": fixture["scope"],
            "source": "decoder-stdout" if lines else "fixture-manifest",
            "source_lines": list(lines),
        },
    }
    return validate("record", result)


def run_one(decoder, fixture, digest, run_id, revision, build_root, config):
    execution = Execution(
        decoder, revision if decoder == "reference" else PINS[decoder]["revision"]
    )
    fmt = fixture["format"]
    if fixture["scope"] == "opaque":
        execution.status, execution.detail = "skipped", "input marked opaque"
        return execution, [
            record(fixture, digest, run_id, execution, 0, status="opaque")
        ]
    if decoder == "reference" and fmt != "dl-continuous-type5":
        execution.status = "completed"
        bits = fixture["bits"]
        crc, evidence = "unknown", None
        if fmt == "mac-type2-crc":
            crc = verify_mac_crc(bits)
            if len(bits) != 140:
                execution.detail = (
                    "Type 2 MAC blocks require 124 data bits and 16 CRC bits"
                )
                return execution, [
                    record(fixture, digest, run_id, execution, 0, status="malformed")
                ]
            evidence, bits = "independent-registered-residue", bits[:124]
        return execution, [
            record(
                fixture,
                digest,
                run_id,
                execution,
                0,
                bits=bits,
                stage="llc-pdu" if fmt == "llc-pdu" else "mac-type1",
                crc=crc,
                evidence=evidence,
            )
        ]
    if decoder != "reference" and fmt == "dl-continuous-type5":
        execution = run_decoder(
            decoder, fixture, build_root, config["decoder_timeout_seconds"]
        )
        if execution.observations:
            return execution, [
                record(
                    fixture,
                    digest,
                    run_id,
                    execution,
                    index,
                    bits=item["bits"],
                    stage="mac-type1",
                    crc="pass",
                    evidence=item["crc_evidence"],
                    upstream=item["detail"],
                    lines=item["lines"],
                )
                for index, item in enumerate(execution.observations)
            ]
        status = "incomplete" if execution.status == "completed" else execution.status
    else:
        execution.detail = f"{decoder} cannot read {fmt}"
        status = "unsupported"
    return execution, [record(fixture, digest, run_id, execution, 0, status=status)]


def golden_check(decoder, rows, fixture, block_check=None):
    expected = fixture.get("expected_bits")
    if (
        expected is not None
        and fixture["format"] == "mac-type2-crc"
        and len(expected) == 140
    ):
        if fixture["bits"] != expected:
            return {
                "decoder": decoder,
                "verdict": "fail",
                "detail": "Type 2 bits differ from expected",
            }
        expected = expected[:124]
    if any(
        row["crc_status"] == "fail" or row["parser_status"] in {"malformed", "error"}
        for row in rows
    ):
        verdict, detail = "fail", "CRC, parser, or process failure"
    elif fixture.get("expected_sysinfo") == []:
        if any(row["bits"] is not None for row in rows):
            verdict, detail = "fail", "Unexpected SYSINFO payload"
        elif block_check and block_check["verdict"] == "pass":
            verdict, detail = (
                "pass",
                "Zero SYSINFO payloads with the expected SYNC block evidence",
            )
        else:
            verdict, detail = (
                "inconclusive",
                "Zero SYSINFO requires a passing SYNC block check",
            )
    elif fixture.get("expected_sysinfo") is not None:
        payloads = [row for row in rows if row["parser_status"] == "parsed"]
        if (
            not payloads
            and fixture.get("expected_sync") is not None
            and block_check
            and block_check["verdict"] == "pass"
        ):
            verdict, detail = (
                "fail",
                "Expected SYSINFO missing with verified SYNC block coverage",
            )
        elif not payloads or any(payload_coordinate(row) is None for row in payloads):
            verdict, detail = (
                "inconclusive",
                "Missing coordinate-bearing SYSINFO observations",
            )
        else:
            actual = [
                {
                    "burst_start_bit": payload_coordinate(row)["burst_start_bit"],
                    "bits": row["bits"],
                }
                for row in payloads
            ]
            if actual == fixture["expected_sysinfo"] and all(
                not row["warnings"] for row in payloads
            ):
                verdict, detail = (
                    "pass",
                    "All SYSINFO coordinates and Type 1 bits match the fixture",
                )
            else:
                verdict, detail = (
                    "fail",
                    "SYSINFO coordinates, Type 1 bits or warnings differ",
                )
    elif len(rows) != 1 or rows[0]["parser_status"] != "parsed" or expected is None:
        verdict, detail = (
            "inconclusive",
            "Requires one parsed observation and expected bits",
        )
    elif rows[0]["bits"] != expected or rows[0]["warnings"]:
        verdict, detail = (
            "fail",
            "Type 1 bits or parser warnings diverge from the clean fixture",
        )
    else:
        verdict, detail = "pass", "Type 1 bits agree with the independent fixture"
    return {"decoder": decoder, "verdict": verdict, "detail": detail}


def replay(path, output, mode, build_root, config, *, review=(), iq_capture=None):
    fixture, digest = load_fixture(path)
    iq = None
    if iq_capture is not None:
        from .iq import recover

        iq = recover(iq_capture, fixture, digest)
        fixture = {
            **fixture,
            "bits": iq.bits,
            "bits_sha256": sha256(iq.bits.encode("ascii")),
        }
    return _replay_fixture(
        fixture, digest, output, mode, build_root, config, review=review, iq=iq
    )


def replay_lab_iq(
    path,
    output,
    build_root,
    config,
    *,
    sample_rate_hz,
    max_bursts,
    approved_plaintext,
    fixture_id,
):
    from .iq import recover_lab

    iq = recover_lab(
        path,
        sample_rate_hz=sample_rate_hz,
        max_bursts=max_bursts,
        approved_plaintext=approved_plaintext,
    )
    fixture = validate(
        "fixture",
        {
            "schema_version": 1,
            "fixture_id": fixture_id,
            "format": "dl-continuous-type5",
            "scope": "lab-plaintext",
            "description": "Type 5 recovered from an approved offline laboratory IQ capture",
            "bits": iq.bits,
            "bit_length": len(iq.bits),
            "bits_sha256": sha256(iq.bits.encode("ascii")),
        },
    )
    return _replay_fixture(
        fixture,
        sha256(canonical(fixture)),
        output,
        "differential",
        build_root,
        config,
        review=(),
        iq=iq,
    )


def _replay_fixture(fixture, digest, output, mode, build_root, config, *, review, iq):
    config = validate("config", config)
    review = validate("review", list(review) if isinstance(review, tuple) else review)
    if review and mode != "differential":
        raise InputError("review evidence applies only to differential comparison")
    revision, dirty = application_version()
    pins = {name: pin["revision"] for name, pin in PINS.items()}
    versions = {
        "python": platform.python_version(),
        "tetra-test": __version__,
        "jsonschema": importlib.metadata.version("jsonschema"),
        "platform": f"{platform.system()}/{platform.machine()}",
    }
    if fixture["scope"] != "opaque" and fixture["format"] in {
        "llc-pdu",
        "dl-continuous-type5",
    }:
        versions["track-b-revision"] = TRACK_B_REVISION
    if fixture["scope"] != "opaque" and fixture["format"] == "dl-continuous-type5":
        for name in DECODERS[mode]:
            if name in PINS:
                _, binary_hash, _ = find_executable(name, build_root)
                if binary_hash is not None:
                    versions[f"{name}-binary-sha256"] = binary_hash
    identity = {
        "fixture_sha256": digest,
        "application_revision": revision,
        "application_dirty": dirty,
        "configuration": {**config, "mode": mode, "review": review},
        "versions": versions,
        "upstream_pins": pins,
    }
    if iq is not None:
        identity["iq_evidence"] = iq.evidence
        versions["numpy"] = iq.numpy_version
        if iq.scipy_version is not None:
            versions["scipy"] = iq.scipy_version
    run_id = sha256(canonical(identity))
    executions, groups, checks, block_checks = [], [], [], []
    expected_sync = fixture.get("expected_sync")
    expected_sch_f = fixture.get("expected_sch_f")
    for decoder in DECODERS[mode]:
        execution, rows = run_one(
            decoder, fixture, digest, run_id, revision, build_root, config
        )
        groups.append(rows)
        block_check = None
        if expected_sync is not None or expected_sch_f is not None:
            block_check = block_golden_check(execution, expected_sync, expected_sch_f)
            block_checks.append(block_check)
        checks.append(golden_check(decoder, rows, fixture, block_check))
        executions.append(execution)
    block_data, block_evidence = prepare_evidence(
        executions, {"run_id": run_id, "fixture_sha256": digest}
    )
    bsch_data, bsch_reference = prepare_bsch(executions, fixture, run_id, digest)
    bsch_verdict = bsch_reference["verdict"] if bsch_reference is not None else None
    comparisons = []
    if mode == "differential":
        if fixture.get("expected_sysinfo") == [] and all(
            check["verdict"] == "pass" for check in checks
        ):
            comparisons = [
                finding(
                    "exact_agreement",
                    None,
                    (),
                    "Both decoders reported zero SYSINFO payloads",
                )
            ]
        else:
            comparisons = compare_payloads(*groups)
        comparisons.extend(review)
    all_checks = checks + block_checks
    if mode == "differential":
        for check in checks:
            if check["verdict"] == "fail" and any(
                row["bits"] is not None for group in groups for row in group
            ):
                comparisons.append(
                    finding(
                        "potential_implementation_defect",
                        None,
                        (),
                        f"{check['decoder']} diverged from the fixture or failed",
                        (SYSINFO_SPEC,),
                    )
                )
    bad_comparisons = {
        "parser_disagreement",
        "crc_disagreement",
        "invalid_input",
        "potential_implementation_defect",
    }
    verdict = "inconclusive"
    crc_disagreement = block_evidence is not None and any(
        item["category"] == "crc_disagreement" for item in block_evidence["comparisons"]
    )
    if (
        (iq is not None and (iq.evidence["mismatched_bits"] or 0) > 0)
        or crc_disagreement
        or bsch_verdict == "fail"
        or any(check["verdict"] == "fail" for check in all_checks)
        or any(item["category"] in bad_comparisons for item in comparisons)
    ):
        verdict = "fail"
    elif (
        bsch_verdict != "inconclusive"
        and all(check["verdict"] == "pass" for check in all_checks)
        and all(
            item["category"] in {"exact_agreement", "representation_difference"}
            for item in comparisons
        )
    ):
        verdict = "pass"
    rows = [row for group in groups for row in group]
    summary = {
        "schema_version": 1,
        "run_id": run_id,
        "fixture_id": fixture["fixture_id"],
        **identity,
        "bits_sha256": fixture["bits_sha256"],
        "record_count": len(rows),
        "executions": [item.manifest() for item in executions],
        "comparisons": comparisons,
        "golden_checks": checks,
        "verdict": verdict,
    }
    if block_evidence is not None:
        summary["block_evidence"] = block_evidence
    if block_checks:
        summary["block_checks"] = block_checks
    if bsch_reference is not None:
        summary["bsch_reference"] = bsch_reference
    evidence_files = {
        name: data
        for name, data in (
            ("blocks.jsonl", block_data),
            ("bsch.jsonl", bsch_data),
            (
                "laboratory-type5.json",
                canonical(fixture)
                if iq is not None and fixture["scope"] == "lab-plaintext"
                else None,
            ),
        )
        if data is not None
    }
    if iq is not None:
        evidence_files["recovered-type5.txt"] = iq.bits.encode("ascii")
    save_run(Path(output), summary, rows, evidence_files)
    return summary


def save_run(output, summary, rows, evidence_files):
    logs = {}
    for execution in summary["executions"]:
        for stream, text in execution["outputs"].items():
            name = f"{execution['decoder']}.{stream}.txt"
            logs[name] = text.encode()
        execution["outputs"] = {
            stream: sha256(logs[f"{execution['decoder']}.{stream}.txt"])
            for stream in execution["outputs"]
        }
    verify_summary = validate("summary", summary)
    output.mkdir(parents=True, exist_ok=False)
    try:
        for name, data in logs.items():
            (output / name).write_bytes(data)
        with (output / "records.jsonl").open("wb") as out:
            for row in rows:
                out.write(canonical(row))
        for name, data in evidence_files.items():
            (output / name).write_bytes(data)
        (output / ".summary.tmp").write_bytes(canonical(verify_summary))
        os.replace(output / ".summary.tmp", output / "summary.json")
    except BaseException:
        shutil.rmtree(output)
        raise


def load_records(directory):
    summary = validate(
        "summary", strict_json(read_limited(Path(directory) / "summary.json"))
    )
    with (Path(directory) / "records.jsonl").open("rb") as source:
        for i in range(summary["record_count"]):
            line = source.readline(2_097_153)
            if not line or len(line) > 2_097_152:
                raise InputError(f"missing or oversized JSONL record {i}")
            row = validate("record", strict_json(line))
            if (
                row["run_id"] != summary["run_id"]
                or row["fixture_id"] != summary["fixture_id"]
            ):
                raise InputError(f"provenance mismatch on record {i}")
            yield row
        if source.read(1):
            raise InputError("JSONL has extra records")
