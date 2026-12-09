"""Export and compare receive-side SYNC CRC observations by physical coordinate."""

from .core import InputError, canonical, read_limited, sha256, strict_json, validate


def coordinate(data):
    return data["burst_start_bit"], data["block_ordinal"]


def crc_comparisons(rows, decoders):
    if len(decoders) != 2:
        return []
    grouped = {}
    for row in rows:
        key = coordinate(row)
        observations = grouped.setdefault(key, {})
        decoder = row["decoder"]
        if decoder in observations:
            raise InputError(f"duplicate block observation at {key} from {decoder}")
        observations[decoder] = row["crc_status"]
    comparisons = []
    for (burst, ordinal), events in sorted(grouped.items()):
        left, right = (events.get(name) for name in decoders)
        if left is None or right is None:
            category = "incomplete_result"
        elif left != right:
            category = "crc_disagreement"
        else:
            category = "exact_agreement"
        comparisons.append(
            {
                "burst_start_bit": burst,
                "block_ordinal": ordinal,
                "category": category,
                "crc": dict(zip(decoders, (left, right), strict=True)),
            }
        )
    return comparisons


def prepare_evidence(executions, identity):
    rows = [
        validate(
            "block",
            {
                **block,
                "schema_version": 1,
                "run_id": identity["run_id"],
                "fixture_sha256": identity["fixture_sha256"],
                "decoder": execution.decoder,
                "decoder_revision": execution.revision,
                "evidence": "upstream-reported",
            },
        )
        for execution in executions
        for block in execution.blocks
    ]
    if not rows:
        return None, None
    data = b"".join(map(canonical, rows))
    evidence = {
        "count": len(rows),
        "sha256": sha256(data),
        "comparisons": crc_comparisons(rows, [item.decoder for item in executions]),
    }
    return data, evidence


def verify_evidence(root, summary):
    evidence = summary.get("block_evidence")
    if evidence is None:
        return None
    data = read_limited(root / "blocks.jsonl")
    if sha256(data) != evidence["sha256"]:
        raise InputError("block evidence hash mismatch")
    rows = [validate("block", strict_json(line)) for line in data.splitlines()]
    if len(rows) != evidence["count"] or any(
        row["run_id"] != summary["run_id"]
        or row["fixture_sha256"] != summary["fixture_sha256"]
        or row["decoder_revision"] != summary["upstream_pins"].get(row["decoder"])
        for row in rows
    ):
        raise InputError("block evidence provenance mismatch")
    expected = crc_comparisons(
        rows, [item["decoder"] for item in summary["executions"]]
    )
    if evidence["comparisons"] != expected:
        raise InputError("block comparisons differ from the recorded evidence")
    return evidence


def block_golden_check(execution, expected_sync, expected_sch_f=None):
    """Check the complete traced inventory against fixed fixture expectations."""
    decoder = execution.decoder
    result = {
        "decoder": decoder,
        "verdict": "inconclusive",
        "detail": "No coordinate-bearing block observations for the fixture expectations",
    }
    expected = {
        (burst["burst_start_bit"], ordinal): burst[field]
        for burst in expected_sync or ()
        if decoder in burst["observed_by"]
        for ordinal, field in enumerate(("bsch_crc", "sch_hd_crc"), start=1)
    }
    expected.update(
        {
            (burst["burst_start_bit"], 0): burst["crc"]
            for burst in expected_sch_f or ()
            if decoder in burst["observed_by"]
        }
    )
    ordinals = ({1, 2} if expected_sync is not None else set()) | (
        {0} if expected_sch_f is not None else set()
    )
    actual = {
        coordinate(item): item["crc_status"]
        for item in execution.blocks
        if item["block_ordinal"] in ordinals
    }
    if not actual:
        return result
    for key in sorted(expected.keys() | actual.keys()):
        target, observed = expected.get(key), actual.get(key)
        if target != observed:
            return {
                "decoder": decoder,
                "verdict": "fail",
                "detail": f"{'SCH/F' if key[1] == 0 else 'SYNC'} offset {key[0]}, block {key[1]} expected "
                f"{target or 'absent'}, observed {observed or 'absent'}",
            }
    return {
        "decoder": decoder,
        "verdict": "pass",
        "detail": f"Expected coordinates and CRCs matched for {len(actual)} blocks",
    }
