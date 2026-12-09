"""Command line entry point for the offline Phase 1 workflow."""

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .adapters.offline import PINS, find_executable
from .block_evidence import verify_evidence
from .bsch_evidence import verify_bsch
from .core import InputError, load_fixture, read_limited, sha256, strict_json, validate
from .inspector import inspect
from .protocol import parse_mac
from .replay import DECODERS, DEFAULT_CONFIG, load_records, replay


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
