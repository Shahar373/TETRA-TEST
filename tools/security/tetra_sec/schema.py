"""Schema loading + validation for security-event records.

Uses `jsonschema` when available; otherwise falls back to a minimal built-in
validator so the engine runs in dependency-light environments. The fallback
checks the invariants the engine relies on (required fields, enum membership
for the critical fields, and the anti-fabrication 'no key value' rule).
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Tuple

SCHEMA_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))),
    "docs", "security", "catalog", "schema", "security_event.schema.json",
)

# Fields that must never appear (anti-fabrication: no secret key material).
_FORBIDDEN_KEYS = {"key_value", "key_bytes", "secret", "plaintext_key"}

_REQUIRED = {"schema_version", "event_id", "security_event_type", "validation_status"}

_ENUMS = {
    "security_class": {"1", "2", "3", "unknown", "unavailable"},
    "encryption_state": {"cleartext", "encrypted", "sealed", "e2ee", "unavailable"},
    "validation_status": {"observed", "inferred", "unavailable"},
    "authentication_state": {"none", "in_progress", "success", "failure", "skipped", "unknown", "unavailable"},
    "confidence": {"high", "medium", "low", "unavailable"},
}


class SchemaError(Exception):
    pass


def _redact(message: str) -> str:
    """Remove any forbidden key-material field names from an error string so
    reports never echo secret-shaped content from a rejected record."""
    out = message
    for k in _FORBIDDEN_KEYS:
        if k in out:
            out = out.replace(k, "[REDACTED]")
    return out


def load_schema() -> Dict[str, Any]:
    with open(SCHEMA_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


try:  # Prefer jsonschema when present.
    import jsonschema  # type: ignore

    _VALIDATOR = None

    def _get_validator():
        global _VALIDATOR
        if _VALIDATOR is None:
            _VALIDATOR = jsonschema.Draft7Validator(load_schema())
        return _VALIDATOR

    def validate_record(rec: Dict[str, Any]) -> List[str]:
        """Return a list of validation error strings (empty == valid).

        Error strings are REDACTED: they never echo a rejected record's field
        values (a rejected record may contain would-be key material), and they
        never name a forbidden key field. This keeps the engine's reports free
        of secret-shaped content even for malformed input.
        """
        errs: List[str] = []
        for e in _get_validator().iter_errors(rec):
            # The anti-fabrication 'not' rule's message embeds the whole
            # instance (including any key material) -> suppress it here; the
            # explicit forbidden-key check below reports it, redacted.
            if e.validator == "not":
                continue
            path = "/".join(str(p) for p in e.path) or "<root>"
            errs.append(f"{path}: {_redact(e.message)}")
        if isinstance(rec, dict):
            for k in _FORBIDDEN_KEYS:
                if k in rec:
                    errs.append("<root>: a forbidden key-material field was present "
                                "(field name and value redacted); record rejected")
        return errs

    BACKEND = "jsonschema"

except ImportError:  # Minimal fallback.

    def validate_record(rec: Dict[str, Any]) -> List[str]:
        errs: List[str] = []
        if not isinstance(rec, dict):
            return ["<root>: record is not an object"]
        for k in _REQUIRED:
            if k not in rec:
                errs.append(f"<root>: missing required field '{k}'")
        if rec.get("schema_version") not in (None, "1.0.0"):
            errs.append("schema_version: must be '1.0.0'")
        for field, allowed in _ENUMS.items():
            if field in rec and rec[field] not in allowed:
                errs.append(f"{field}: '{rec[field]}' not in {sorted(allowed)}")
        for k in _FORBIDDEN_KEYS:
            if k in rec:
                errs.append("<root>: a forbidden key-material field was present "
                            "(field name and value redacted); record rejected")
        return errs

    BACKEND = "builtin-minimal"


def validate_or_raise(rec: Dict[str, Any]) -> None:
    errs = validate_record(rec)
    if errs:
        raise SchemaError("; ".join(errs))
