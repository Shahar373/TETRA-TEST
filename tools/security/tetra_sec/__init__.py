"""tetra_sec - Track C offline passive security analysis engine.

Consumes versioned, offline security-event records (synthetic fixtures or
authorized laboratory recordings) and produces an evidence-tagged security
analysis. It performs NO RF transmission and NO live-network interaction.

Core discipline (enforced in code and tests):
  * Separate OBSERVED facts from INFERRED properties.
  * Report encrypted/unavailable fields as 'unavailable', never guess.
  * Never emit secret key material.
  * Every finding carries an evidence class and a confidence.
"""
from .engine import SecurityAnalysisEngine, analyze_records
from .events import SecurityEvent, UNAVAILABLE
from .schema import load_schema, validate_record, SchemaError

__all__ = [
    "SecurityAnalysisEngine", "analyze_records",
    "SecurityEvent", "UNAVAILABLE",
    "load_schema", "validate_record", "SchemaError",
]

SCHEMA_VERSION = "1.0.0"
