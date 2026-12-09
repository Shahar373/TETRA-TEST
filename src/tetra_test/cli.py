"""Command line entry point for the offline Phase 1 workflow."""

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .adapters.offline import PINS, find_executable
from .block_evidence import verify_evidence
from .bsch_evidence import verify_bsch
from .core import (
    MAX_BITS,
    InputError,
    load_fixture,
    read_limited,
    sha256,
    strict_json,
    validate,
)
from .inspector import inspect
from .protocol import parse_mac
from .replay import DECODERS, DEFAULT_CONFIG, load_records, replay, replay_lab_iq


def emit(value):
    print(json.dumps(value, indent=2))


def report(path, as_json):
    root = Path(path)
    summary = validate("summary", strict_json(read_limited(root / "summary.json")))
    count = sum(1 for _ in load_records(root))
    for execution in summary["executions"]:
        for name, digest in execution["outputs"].items():
            if name not in {"stdout", "stderr"}:
                raise InputError("unrecognized decoder output stream")
            log = root / f"{execution['decoder']}.{name}.txt"
            if not digest or sha256(read_limited(log, 12_582_912)) != digest:
                raise InputError(f"decoder log hash mismatch: {log.name}")
    evidence = verify_evidence(root, summary)
    bsch = verify_bsch(root, summary)
    iq = summary.get("iq_evidence")
    if iq is not None:
        recovered = read_limited(root / "recovered-type5.txt", MAX_BITS)
        if (
            len(recovered) != iq["bit_count"]
            or sha256(recovered) != summary["bits_sha256"]
        ):
            raise InputError("recovered Type 5 evidence hash or bit count mismatch")
        if iq.get("scope") == "lab-plaintext":
            fixture_path = root / "laboratory-type5.json"
            fixture, digest = load_fixture(fixture_path)
            if (
                digest != summary["fixture_sha256"]
                or fixture["bits_sha256"] != summary["bits_sha256"]
            ):
                raise InputError("laboratory Type 5 fixture provenance mismatch")
    if as_json:
        emit(summary)
        return
    print(
        f"Fixture {summary['fixture_id']}  |  Verdict {summary['verdict']}  |  Records {count}"
    )
    for outcome, check in zip(
        summary["executions"], summary["golden_checks"], strict=True
    ):
        detail = f" ({outcome['detail']})" if outcome["detail"] else ""
        print(
            f"{outcome['decoder']}  {outcome['status']}{detail}  |  Golden {check['verdict']}"
        )
    for check in summary.get("block_checks", ()):
        print(
            f"{check['decoder']} block check {check['verdict']}  |  {check['detail']}"
        )
    for item in summary["comparisons"]:
        print(f"{item['category']}  {item['detail']}")
    if evidence:
        outcomes = evidence["comparisons"]

        def count(category):
            return sum(item["category"] == category for item in outcomes)

        print(
            f"Block observations {evidence['count']}  |  "
            f"CRC agreements {count('exact_agreement')}  |  "
            f"CRC disagreements {count('crc_disagreement')}  |  "
            f"Unpaired {count('incomplete_result')}"
        )
    if bsch is not None:
        print(
            f"BSCH reference {bsch['verdict']}  |  {bsch['count']} burst coordinates  |  "
            f"{bsch['comparisons']['exact_agreement']} matching Type 1 comparisons"
        )
    if iq is not None:
        comparison = (
            f"Type 5 bit disagreements {iq['mismatched_bits']}/{iq['bit_count']}"
            if iq["mismatched_bits"] is not None
            else f"Recovered {iq['bit_count']} Type 5 bits (observational)"
        )
        print(
            f"IQ {comparison}  |  Estimated frequency offset {iq['estimated_frequency_hz']:.2f} Hz"
        )
    print(f"Run {summary['run_id']}")


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)

    for label in ("doctor", "capabilities"):
        command = commands.add_parser(label)
        command.add_argument("--build-root", default=".build/upstream")

    fixture = commands.add_parser("fixture").add_subparsers(
        dest="fixture_command", required=True
    )
    fixture.add_parser("validate").add_argument("input")

    inspector = commands.add_parser("inspect")
    inspector.add_argument("input", help="fixture manifest or experiment directory")
    inspector.add_argument("--record", type=int, help="zero-based JSONL record index")
    inspector.add_argument(
        "--field-significance", choices=("msb", "lsb"), default="msb"
    )

    for label in ("replay", "compare"):
        command = commands.add_parser(label)
        command.add_argument("input")
        command.add_argument("--out", required=True)
        command.add_argument("--build-root", default=".build/upstream")
        command.add_argument("--config")
        command.add_argument(
            "--review", help="JSON review findings with cited evidence"
        )
        if label == "replay":
            command.add_argument("--mode", choices=DECODERS, default="reference")
    iq = commands.add_parser(
        "iq", help="offline π/4-DQPSK synthetic conformance and approved lab replay"
    ).add_subparsers(dest="iq_command", required=True)
    synth = iq.add_parser("synthesize")
    synth.add_argument("fixture")
    synth.add_argument("--out", required=True)
    synth.add_argument("--sps", type=int, choices=(4, 8, 16), default=8)
    synth.add_argument("--sample-offset", type=int, default=3)
    synth.add_argument("--frequency-offset-hz", type=float, default=900)
    synth.add_argument("--snr-db", type=float, default=20)
    synth.add_argument("--seed", type=int, default=26)
    synth.add_argument("--blind", action="store_true")
    synth.add_argument("--leading-symbols", type=int, default=0)
    synth.add_argument("--sample-rate-hz", type=int)
    iq_compare = iq.add_parser("compare")
    iq_compare.add_argument(
        "capture", help="directory containing iq.json and signal.cf32"
    )
    iq_compare.add_argument("--fixture", required=True)
    iq_compare.add_argument("--out", required=True)
    iq_compare.add_argument("--build-root", default=".build/upstream")
    iq_compare.add_argument("--config")
    lab = iq.add_parser(
        "lab-replay",
        help="observational replay of approved offline laboratory cf32le IQ",
    )
    lab.add_argument("capture", help="raw little-endian float32 I/Q sample file")
    lab.add_argument("--sample-rate-hz", type=int, required=True)
    lab.add_argument("--approved-lab-plaintext", action="store_true", required=True)
    lab.add_argument("--fixture-id", default="approved-lab-iq")
    lab.add_argument("--max-bursts", type=int, default=64)
    lab.add_argument("--out", required=True)
    lab.add_argument("--build-root", default=".build/upstream")
    lab.add_argument("--config")

    report_command = commands.add_parser("report")
    report_command.add_argument("directory")
    report_command.add_argument("--json", action="store_true")
    commands.add_parser(
        "selftest", help="verify the installed schema and basic independent parsing"
    )
    return parser


def main(argv=None):
    parser = arguments()
    args = parser.parse_args(argv)
    try:
        if args.command in {"doctor", "capabilities"}:
            checks = {}
            for name, pin in PINS.items():
                binary, digest, reason = find_executable(name, args.build_root)
                checks[name] = {
                    "status": "ready" if binary else "unavailable",
                    "detail": reason,
                    "revision": pin["revision"],
                    "binary_sha256": digest,
                    "verified_at_runtime": False,
                    "input": "dl-continuous-type5",
                    "normalized_output": "MAC SYSINFO Type 1",
                }
            emit(
                {
                    "version": __version__,
                    "decoders": checks,
                    "reference": ["mac-type1", "mac-type2-crc", "llc-pdu"],
                    "bsch_cross_check": "coordinate-bearing offline SYNC bursts",
                    "uplink": "unsupported",
                    "hardware_input": "unsupported",
                    "iq_fixture_input": "synthetic cf32le π/4-DQPSK with tetra-test[iq]",
                    "iq_lab_input": "approved offline plaintext cf32le with tetra-test[iq]",
                    "differential": "ready"
                    if all(item["status"] == "ready" for item in checks.values())
                    else "unavailable",
                }
            )
            return (
                int(
                    args.command == "doctor"
                    and any(item["status"] != "ready" for item in checks.values())
                )
                * 2
            )
        if args.command == "fixture":
            fixture, digest = load_fixture(args.input)
            emit(
                {
                    key: fixture[key]
                    for key in ("fixture_id", "format", "scope", "bit_length")
                }
                | {"fixture_sha256": digest}
            )
        elif args.command == "inspect":
            if args.record is None:
                fixture, _ = load_fixture(args.input)
                result = inspect(fixture, args.field_significance)
                emit(result)
            else:
                match = None
                for index, row in enumerate(load_records(args.input)):
                    if index == args.record:
                        match = row
                if match is None:
                    raise InputError("record index out of range")
                emit(
                    match
                    if match["bits"] is None
                    else {
                        "record": match,
                        "inspect": inspect(
                            {
                                "format": match["stage"],
                                "bits": match["bits"],
                                "scope": match["provenance"]["scope"],
                            },
                            args.field_significance,
                        ),
                    }
                )
        elif args.command in {"replay", "compare"}:
            config = (
                strict_json(read_limited(args.config))
                if args.config
                else DEFAULT_CONFIG
            )
            mode = "differential" if args.command == "compare" else args.mode
            review = strict_json(read_limited(args.review)) if args.review else ()
            result = replay(
                args.input, args.out, mode, args.build_root, config, review=review
            )
            report(args.out, False)
            return {"pass": 0, "fail": 1, "inconclusive": 2}[result["verdict"]]
        elif args.command == "iq":
            if args.iq_command == "synthesize":
                from .iq import synthesize

                emit(
                    synthesize(
                        args.fixture,
                        args.out,
                        sps=args.sps,
                        sample_offset=args.sample_offset,
                        frequency_hz=args.frequency_offset_hz,
                        snr_db=args.snr_db,
                        seed=args.seed,
                        blind=args.blind,
                        leading_symbols=args.leading_symbols,
                        sample_rate_hz=args.sample_rate_hz,
                    )
                )
            else:
                config = (
                    strict_json(read_limited(args.config))
                    if args.config
                    else DEFAULT_CONFIG
                )
                if args.iq_command == "lab-replay":
                    result = replay_lab_iq(
                        args.capture,
                        args.out,
                        args.build_root,
                        config,
                        sample_rate_hz=args.sample_rate_hz,
                        max_bursts=args.max_bursts,
                        approved_plaintext=args.approved_lab_plaintext,
                        fixture_id=args.fixture_id,
                    )
                else:
                    result = replay(
                        args.fixture,
                        args.out,
                        "differential",
                        args.build_root,
                        config,
                        iq_capture=args.capture,
                    )
                report(args.out, False)
                return {"pass": 0, "fail": 1, "inconclusive": 2}[result["verdict"]]
        elif args.command == "report":
            report(args.directory, args.json)
        elif args.command == "selftest":
            validate("config", DEFAULT_CONFIG)
            parsed = parse_mac("1000")
            if parsed["status"] != "incomplete" or parsed["message_type"] != "SYSINFO":
                raise InputError("unexpected parser self-test result")
            print("Self-test passed (schema and independent parser)")
        return 0
    except (InputError, OSError) as exc:
        print(f"tetra-test: {exc}", file=sys.stderr)
        return 2
