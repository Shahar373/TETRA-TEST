"""Compare an independent reference with the receive-side BSCH observations."""

from .bsch import decode_bsch
from .core import InputError, canonical, read_limited, sha256, strict_json, validate
from .track_b import TRACK_B_REVISION, interpret


def agreement(block, reference):
    if not reference["unique_path"]:
        return "ambiguous_reference"
    reference_crc = "pass" if reference["crc_valid"] else "fail"
    if block["crc_status"] != reference_crc:
        return "crc_disagreement"
    if reference_crc == "fail":
        return "both_rejected"
    bits = block.get("bsch_type1_bits")
    if bits is None:
        return "incomplete"
    return (
        "exact_agreement" if bits == reference["type1_bits"] else "type1_disagreement"
    )


def _summarize(rows, digest):
    counts = {
        category: sum(
            peer["agreement"] == category for row in rows for peer in row["upstream"]
        )
        for category in (
            "exact_agreement",
            "both_rejected",
            "crc_disagreement",
            "type1_disagreement",
            "incomplete",
            "ambiguous_reference",
        )
    }
    verdict = "pass"
    if counts["crc_disagreement"] or counts["type1_disagreement"]:
        verdict = "fail"
    elif counts["incomplete"] or counts["ambiguous_reference"]:
        verdict = "inconclusive"
    return {
        "count": len(rows),
        "sha256": digest,
        "verdict": verdict,
        "comparisons": counts,
    }


def prepare_bsch(executions, fixture, run_id, fixture_sha256):
    if fixture["scope"] == "opaque" or fixture["format"] != "dl-continuous-type5":
        return None, None
    by_offset = {}
    for execution in executions:
        for block in execution.blocks:
            if block["channel"] == "BSCH" and block["block_ordinal"] == 1:
                by_offset.setdefault(block["input_start_bit"], []).append(
                    (execution.decoder, block)
                )

    rows = []
    for start, block_group in sorted(by_offset.items()):
        reference = decode_bsch(fixture["bits"][start : start + 120])
        accepted = reference["validation"] == "pass"
        bits = reference["type1_bits"] if accepted else None
        rows.append(
            validate(
                "bsch",
                {
                    "schema_version": 1,
                    "run_id": run_id,
                    "fixture_sha256": fixture_sha256,
                    "reference_revision": TRACK_B_REVISION,
                    "burst_start_bit": block_group[0][1]["burst_start_bit"],
                    "input_start_bit": start,
                    "input_bit_length": 120,
                    "scope": fixture["scope"],
                    "type1_bits": bits,
                    "crc_valid": reference["crc_valid"],
                    "unique_path": reference["unique_path"],
                    "distance": reference["distance"],
                    "interpretation": interpret("SYNC", bits)
                    if bits is not None
                    else None,
                    "upstream": [
                        {
                            "decoder": decoder,
                            "crc_status": block["crc_status"],
                            "agreement": agreement(block, reference),
                        }
                        for decoder, block in block_group
                    ],
                },
            )
        )
    if not rows:
        return None, None
    data = b"".join(map(canonical, rows))
    return data, _summarize(rows, sha256(data))


def verify_bsch(root, summary):
    evidence = summary.get("bsch_reference")
    if evidence is None:
        return None
    data = read_limited(root / "bsch.jsonl")
    digest = sha256(data)
    if digest != evidence["sha256"]:
        raise InputError("BSCH evidence hash mismatch")
    rows = [validate("bsch", strict_json(line)) for line in data.splitlines()]
    for row in rows:
        if (
            row["run_id"] != summary["run_id"]
            or row["fixture_sha256"] != summary["fixture_sha256"]
            or row["reference_revision"] != summary["versions"].get("track-b-revision")
        ):
            raise InputError("BSCH reference provenance mismatch")
    if _summarize(rows, digest) != evidence:
        raise InputError("BSCH comparison summary differs from the reference evidence")
    return evidence
