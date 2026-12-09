"""Compare like-for-like MAC observations without an upstream oracle."""

from .block_evidence import coordinate

DIFFERENTIAL_FIELDS = ("bits", "bit_length", "layer", "message_type", "parser_status")


def finding(category, sequence, fields, detail, references=()):
    return {
        "category": category,
        "sequence": sequence,
        "fields": list(fields),
        "detail": detail,
        "references": list(references),
    }


def compare(left, right):
    """Pair SYSINFO occurrences only when the observed counts agree."""
    if not left or not right or len(left) != len(right):
        return [
            finding(
                "incomplete_result",
                None,
                (),
                f"Observation counts {len(left)} and {len(right)}",
            )
        ]
    results = []
    for index, (first, second) in enumerate(zip(left, right, strict=True)):
        if first["parser_status"] in {"malformed", "error"} or second[
            "parser_status"
        ] in {"malformed", "error"}:
            item = finding(
                "invalid_input",
                index,
                ("parser_status",),
                "At least one item is malformed",
            )
        elif (
            first["parser_status"] == "unsupported"
            or second["parser_status"] == "unsupported"
        ):
            item = finding(
                "unsupported_feature",
                index,
                ("parser_status",),
                "Feature outside parser coverage",
            )
        elif first["stage"] != second["stage"] or any(
            record["parser_status"] in {"incomplete", "opaque", "unavailable"}
            for record in (first, second)
        ):
            item = finding(
                "incomplete_result", index, ("stage",), "No comparable stage output"
            )
        elif {first["crc_status"], second["crc_status"]} == {"pass", "fail"}:
            item = finding(
                "crc_disagreement", index, ("crc_status",), "CRC statuses differ"
            )
        elif first["bits"] is None or second["bits"] is None:
            item = finding(
                "incomplete_result", index, ("bits",), "Decoded bits unavailable"
            )
        else:
            fields = [
                name for name in DIFFERENTIAL_FIELDS if first[name] != second[name]
            ]
            if fields:
                item = finding(
                    "parser_disagreement",
                    index,
                    fields,
                    "Canonical stage output differs",
                )
            elif first["crc_status"] != second["crc_status"]:
                item = finding(
                    "incomplete_result",
                    index,
                    ("crc_status",),
                    "CRC status unavailable on one side",
                )
            elif (first.get("upstream") or {}).get("representation") != (
                second.get("upstream") or {}
            ).get("representation"):
                item = finding(
                    "representation_difference",
                    index,
                    (),
                    "Canonical observations agree",
                )
            else:
                item = finding(
                    "exact_agreement", index, (), "Canonical Type 1 observations agree"
                )
        results.append(item)
    return results


def payload_coordinate(row):
    return (row.get("upstream") or {}).get("block_coordinate")


def compare_payloads(left, right):
    """Use Type 5 coordinates when available and retain the Phase 1 stock path."""
    if not any(payload_coordinate(row) for row in (*left, *right)):
        return compare(left, right)
    sides = []
    unmatched = 0
    for rows in (left, right):
        indexed = {}
        for row in rows:
            anchor = payload_coordinate(row)
            if anchor is None:
                unmatched += row["bits"] is not None
                continue
            indexed.setdefault(coordinate(anchor), []).append(row)
        sides.append(indexed)
    results = []
    first, second = sides
    for index, key in enumerate(sorted(first.keys() | second.keys())):
        a, b = first.get(key, []), second.get(key, [])
        if len(a) == len(b) == 1:
            (item,) = compare(a, b)
        else:
            item = finding(
                "incomplete_result", None, (), f"SYSINFO counts {len(a)} and {len(b)}"
            )
        item["sequence"] = index
        item["detail"] = f"SYNC offset {key[0]}, block {key[1]}. {item['detail']}"
        results.append(item)
    if unmatched:
        results.append(
            finding(
                "incomplete_result",
                None,
                (),
                f"{unmatched} SYSINFO observations lack a common coordinate",
            )
        )
    return results
