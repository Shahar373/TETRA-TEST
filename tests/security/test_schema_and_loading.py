"""Schema validation + fail-closed JSONL loading."""
from conftest import fixture

from tetra_sec.schema import validate_record, load_schema, BACKEND
from tetra_sec.events import load_jsonl


def _valid_record():
    return {
        "schema_version": "1.0.0", "event_id": "x1",
        "security_event_type": "traffic", "validation_status": "observed",
        "security_class": "3", "encryption_state": "encrypted",
    }


def test_schema_file_loads():
    s = load_schema()
    assert s["title"].startswith("TETRA")
    assert s["properties"]["schema_version"]["const"] == "1.0.0"


def test_valid_record_passes():
    assert validate_record(_valid_record()) == []


def test_forbidden_key_material_rejected_and_redacted():
    rec = _valid_record()
    rec["key_value"] = "DEADBEEF"
    errs = validate_record(rec)
    assert errs, "forbidden key field must be rejected"
    # The rejection must NOT echo the forbidden field name or its value.
    joined = " ".join(errs)
    assert "key_value" not in joined
    assert "DEADBEEF" not in joined
    assert any("forbidden key-material" in e for e in errs)


def test_bad_enum_rejected():
    rec = _valid_record()
    rec["security_class"] = "9"
    assert any("security_class" in e for e in validate_record(rec))


def test_missing_required_rejected():
    rec = _valid_record()
    del rec["event_id"]
    assert any("event_id" in e for e in validate_record(rec))


def test_fail_closed_loading():
    lr = load_jsonl(fixture("malformed.jsonl"))
    # 2 valid (m1, m7); 6 rejected (1 parse + 5 schema).
    assert len(lr.events) == 2
    assert len(lr.parse_errors) == 1
    assert len(lr.schema_errors) == 5
    ids = {e.event_id for e in lr.events}
    assert ids == {"m1", "m7"}


def test_backend_reported():
    assert BACKEND in ("jsonschema", "builtin-minimal")
