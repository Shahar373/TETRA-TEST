"""Standalone TETRA standards research CLI for local fixtures."""
import argparse
import json
from pathlib import Path

from research.reference.bitreader import BitReader, ParseError
from research.reference.protocol import PROTECTION_STATES, parse_pdu
from research.reference.protocol.bsch import decode_bsch
from research.reference.protocol.registry import REGISTRY_PATH, load_registry
from research.reference.voice import conformance, decode_serial, serial_metrics, write_wav

ROOT = Path(__file__).resolve().parent


def _contains(expected, actual, path="$"):
    if isinstance(expected, dict) and isinstance(actual, dict):
        for key, value in expected.items():
            if key not in actual:
                return f"{path}.{key}: missing"
            problem = _contains(value, actual[key], f"{path}.{key}")
            if problem:
                return problem
        return None
    return None if expected == actual else f"{path}: {expected!r} != {actual!r}"


def _field_mapping(record):
    if "fields" in record and record["fields"]:
        record["fields"] = {field["id"]: field["value"] for field in record["fields"]}
    if "mle" in record:
        _field_mapping(record["mle"])
    return record


def _vector_result(op, data):
    if op == "parse":
        return _field_mapping(parse_pdu(data["pdu"], BitReader(data["bits"]),
                                        protection=data["protection"], direction=data["direction"]))
    if op == "read":
        r = BitReader.from_fixture(data["value"], data["encoding"], data.get("bit_count"),
                                   data.get("offset", 0), data.get("order", "msb"))
        return {"value": r.read_int(data["width"])}
    if op == "bsch":
        return decode_bsch(data["bits"])
    if op == "voice_metrics":
        return serial_metrics(bytes.fromhex(data["hex"]))
    raise ValueError(f"unknown vector operation: {op}")


def run_vectors(path):
    manifest = json.loads(Path(path).read_text(encoding="utf-8"))
    results, ids = [], set()
    for vector in manifest["independently_derived"]:
        if vector["id"] in ids:
            raise ValueError(f"duplicate vector: {vector['id']}")
        ids.add(vector["id"])
        try:
            outcome = _vector_result(vector["operation"], vector["input"])
        except ParseError as error:
            outcome = {"error": error.as_dict()}
        problem = _contains(vector["expected"], outcome)
        results.append({"id": vector["id"], "passed": problem is None, "reason": problem})
    passed = sum(row["passed"] for row in results)
    return {"passed": passed, "failed": len(results)-passed, "results": results}


def _reader(args):
    return BitReader.from_fixture(args.value, args.encoding, args.bit_count, args.offset, args.byte_order)


def _fixture_args(parser):
    parser.add_argument("value", help="inline binary or hex digits, or @path to a fixture file")
    parser.add_argument("--encoding", choices=("bin", "hex", "file-bytes"), default="bin")
    parser.add_argument("--bits", dest="bit_count", type=int)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--byte-order", choices=("msb", "lsb"), default="msb")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("inspect", "parse", "bsch", "data"):
        command = commands.add_parser(name)
        _fixture_args(command)
        if name in ("parse", "data"):
            command.add_argument("--pdu", required=True)
            command.add_argument("--protection", choices=PROTECTION_STATES, default="unknown")
            command.add_argument("--direction", choices=("downlink", "uplink"), default="downlink")
        if name == "data":
            command.add_argument("--format", choices=("json","hex","bin","text"), default="json")
    commands.add_parser("vectors").add_argument("--manifest", default=ROOT/"vectors/manifest.json")
    commands.add_parser("registry").add_argument("--path", default=REGISTRY_PATH)
    commands.add_parser("coverage")
    voice = commands.add_parser("voice-conformance")
    voice.add_argument("codec_zip")
    voice.add_argument("vectors_zip")
    voice.add_argument("--compiler", default="cc")
    voice.add_argument("--wav")
    decode = commands.add_parser("voice-decode")
    decode.add_argument("codec_zip")
    decode.add_argument("serial_file")
    decode.add_argument("wav_file")
    decode.add_argument("--compiler", default="cc")
    decode.add_argument("--protection", choices=PROTECTION_STATES, default="unknown")
    wav = commands.add_parser("wav")
    wav.add_argument("plaintext_pcm")
    wav.add_argument("wav_file")
    args = parser.parse_args(argv)
    code = 0
    try:
        if args.command in ("inspect", "parse", "bsch", "data"):
            if args.encoding == "file-bytes":
                if not args.value.startswith("@"):
                    raise ValueError("file-bytes encoding requires @path")
                args.value = Path(args.value[1:]).read_bytes().hex()
                args.encoding = "hex"
            elif args.value.startswith("@"):
                args.value = "".join(Path(args.value[1:]).read_text(encoding="ascii").split())
            reader = _reader(args)
            if args.command == "inspect":
                result = reader.read_remaining()
            elif args.command == "bsch":
                result = decode_bsch(reader.read_bits(reader.remaining))
                code = int(result["validation"] != "pass")
            else:
                result = parse_pdu(args.pdu, reader, protection=args.protection, direction=args.direction)
                if args.command == "data" and args.format != "json":
                    if args.format == "text":
                        application = result.get("application", {})
                        decoded = application.get("parsed", {}).get("application", application)
                        text = decoded.get("text")
                        if text is None:
                            raise ValueError("decoded text unavailable")
                        print(text)
                    else:
                        print(result["raw"]["hex" if args.format == "hex" else "bits"])
                    return 0
        elif args.command == "vectors":
            result = run_vectors(args.manifest)
            code = int(result["failed"] != 0)
        elif args.command == "registry":
            registry = load_registry(args.path)
            result = {"status":"pass","schema_version":registry["schema_version"],
                      "pdus":len(registry["pdus"]),"fields":sum(len(p["fields"]) for p in registry["pdus"])}
        elif args.command == "coverage":
            result = json.loads((ROOT/"coverage.json").read_text(encoding="utf-8"))
        elif args.command == "voice-conformance":
            result = conformance(args.codec_zip, args.vectors_zip, compiler=args.compiler, wav_path=args.wav)
            code = int(not result["passed"])
        elif args.command == "voice-decode":
            result = decode_serial(args.codec_zip, args.serial_file, args.wav_file,
                                   protection=args.protection, compiler=args.compiler)
        else:
            pcm = Path(args.plaintext_pcm).read_bytes()
            write_wav(pcm, args.wav_file)
            result = {"output_samples":len(pcm)//2,"duration_seconds":len(pcm)/16000,"sample_rate":8000}
    except ParseError as error:
        result, code = {"error":error.as_dict()}, 1
    except (KeyError, TypeError, ValueError, OSError) as error:
        result, code = {"error":{"code":"invalid_input","detail":str(error)}}, 1
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
