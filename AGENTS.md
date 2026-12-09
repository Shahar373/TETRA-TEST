# Repository instructions

Work inside TETRA-TEST. Keep upstream revisions pinned and submodule
sources unmodified. Synchronize the Git links with the packaged revision
manifest whenever an audit approves a change. Keep upstream-specific
handling in the adapters.

Use only synthetic or approved offline plaintext fixtures for decoder
tests. Commit only synthetic data. Keep real subscriber information,
keys and recordings out of Git. Keep encrypted inputs opaque and keep
security modeling limited to abstract events and defensive checks.

Record the standard edition and clause for new interpretations. Add
independent expected values and malformed-input coverage for each supported
definition. Preserve provenance and use explicit unknown states for missing
values. Treat upstream output as evidence with an identified source.

Run `ruff check src tests tools`, `pytest -q`, and CTest before proposing
a merge. With built decoders, set `TETRA_REQUIRE_UPSTREAMS=1` so a missing
adapter is a test failure. Keep test reports accurate about skipped,
unavailable and failed tests.
