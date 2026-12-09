"""Build pinned lower-MAC probes against local upstream checkouts."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from research.cli import ROOT
from research.reference.protocol.bsch import decode_bsch

REVISIONS = {
    "osmo": "59fb603999ca1c0302366e07253fd65b2d1fe7ca",
    "kit": "7306a08c2dc753de636aaea8187e6ac5a3a99d02",
    "libosmocore": "4a0db85e505e1b51f7307c0433ee4faaf7a932cd",
    "rapidjson": "297637bc0a0f00dc504dbc1a47ebdaa577f8ae19",
}
ADAPTERS = Path(__file__).resolve().parent


def _verify_checkout(path, revision):
    current = subprocess.check_output(["git", "-C", path, "rev-parse", "HEAD"], text=True).strip()
    changed = subprocess.check_output(["git", "-C", path, "status", "--porcelain",
                                       "--untracked-files=no"], text=True)
    if current != revision or changed:
        raise ValueError(f"expected clean tracked checkout at {revision}: {path}")


def _files(base, names, suffix):
    return [str(base / (name + suffix)) for name in names.split()]


def _build(args, tmp):
    headers = tmp/"include"
    generated = headers/"osmocom/core"
    generated.mkdir(parents=True)
    template = (args.libosmocore/"include/osmocom/core/bitXXgen.h.tpl").read_text()
    for width in (16,32,64):
        (generated/f"bit{width}gen.h").write_text(template.replace("XX", str(width)))
    (headers/"config.h").touch()  # Select generic libosmocore paths.
    (headers/"talloc.h").write_text("int talloc_free(void *);\nchar *talloc_strdup(const void *, const char *);\n")
    # Unused talloc helpers are excluded at link time. No talloc calls are stubbed.
    flags = ["-O2", "-ffunction-sections", "-fdata-sections", "-Wl,--gc-sections"]
    osmo = tmp/"osmo-bsch"
    subprocess.run([args.cc, "-std=gnu11", *flags, f"-I{headers}", f"-I{args.osmo/'src'}",
        f"-I{args.libosmocore/'include'}", str(ADAPTERS/"bsch_osmo.c"),
        *_files(args.osmo/"src/lower_mac","tetra_scramb tetra_interleave tetra_conv_enc viterbi viterbi_cch crc_simple",".c"),
        *_files(args.libosmocore/"src/core","conv conv_acc conv_acc_generic",".c"),
        "-o", str(osmo)], check=True)
    kit = tmp/"kit-bsch"
    subprocess.run([args.cxx, "-std=c++17", *flags, "-fno-access-control",
        f"-I{args.kit/'decoder'}", f"-I{args.rapidjson/'include'}", str(ADAPTERS/"bsch_kit.cc"),
        *_files(args.kit/"decoder/mac", "mac macdefrag coding viterbi", ".cc"),
        *_files(args.kit/"decoder/common", "log layer pdu", ".cc"),
        "-o", str(kit)], check=True)
    return {"osmo":osmo,"kit":kit}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in REVISIONS:
        parser.add_argument(name, type=Path)
    parser.add_argument("--cc", default="cc")
    parser.add_argument("--cxx", default="g++")
    args = parser.parse_args()
    for name, revision in REVISIONS.items():
        path = getattr(args, name).resolve()
        _verify_checkout(path, revision)
        setattr(args, name, path)
    bundle = json.loads((ROOT/"vectors/manifest.json").read_text())
    vectors = [v for v in bundle["independently_derived"] if v["operation"] == "bsch"]
    rows = []
    with tempfile.TemporaryDirectory(prefix="tetra-bsch-diff-") as temp:
        probes = _build(args, Path(temp))
        data = "".join(v["input"]["bits"] + "\n" for v in vectors)
        actual = {name: subprocess.check_output([path], input=data, text=True).splitlines()
                  for name, path in probes.items()}
        if any(len(output) != len(vectors) for output in actual.values()):
            raise ValueError("wrong number of results from upstream probe")
        for index, vector in enumerate(vectors):
            expected = vector["expected"]
            expected_line = expected["type_1"]["bits"] + " " + str(int(expected["crc_valid"]))
            reference = decode_bsch(vector["input"]["bits"])
            reference_line = reference["type_1"]["bits"] + " " + str(int(reference["crc_valid"]))
            rows.append({"id":vector["id"], "reference":reference_line == expected_line,
                         **{name:values[index] == expected_line for name,values in actual.items()}})
    passed = all(all(value for key,value in row.items() if key!="id") for row in rows)
    print(json.dumps({"passed":passed,"revisions":REVISIONS,"vectors":rows},sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
