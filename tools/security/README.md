# Track C — Passive Security Analysis Engine (Python)

Pure-stdlib engine (optionally uses `jsonschema` when installed) that consumes
**offline** security-event records (synthetic fixtures or authorized lab
recordings) and emits an evidence-tagged analysis. **No RF, no network.**

## Run

```sh
export PYTHONPATH=tools/security
python3 -m tetra_sec.cli validate testdata/security/fixtures/malformed.jsonl
python3 -m tetra_sec.cli analyze  testdata/security/fixtures/multi_cipher_risky.jsonl
python3 -m tetra_sec.cli analyze  testdata/security/fixtures/e2ee_weak.jsonl --json
```

Tests: `python3 -m pytest tests/security -q` (currently **20/20 pass**).

## What it does

1. **Fail-closed loading** — malformed/invalid records are rejected and reported
   per line; a bad record never crashes a run and never enters the analysis.
   Rejection messages are **redacted** (never echo a rejected record's field
   names/values, in case it contained would-be key material).
2. **Observed summary** — counts by event type, class, algorithm, encryption
   state, auth state (facts only).
3. **Unavailable report** — counts how often each security field was
   `unavailable`; the engine never substitutes a guessed value.
4. **Security-state transitions** — class and encryption-state changes per
   context, with downgrade flags.
5. **Findings** — configuration-risk + anomaly rules, each tagged with
   `evidence_class`, `confidence`, `kind` (observation|inference), CVE and
   standard references. Inferences are **capped at `HYPOTHETICAL`**.

## Rules (current)

| rule_id | severity | evidence | CVE |
|---------|----------|----------|-----|
| R-WEAK-ALGO | high | SOURCE-DOCUMENTED | CVE-2022-24402 |
| R-SUSPECT-ALGO | medium | SOURCE-DOCUMENTED (low conf.) | — (TEA4/TEA7 blog claim) |
| R-MULTI-CIPHER | critical | SOURCE-DOCUMENTED | CVE-2025-52943 |
| R-E2EE-WEAK-KEY | critical | SOURCE-DOCUMENTED | CVE-2025-52941 |
| R-E2EE-ABSENT | high | HYPOTHETICAL (inference) | CVE-2022-24402 |
| R-AUTH-SKIPPED | high | SOURCE-DOCUMENTED | CVE-2025-52944 |
| R-CLEARTEXT-DOWNLINK | high | SOURCE-DOCUMENTED | CVE-2025-52944 / -24404 |
| R-OTAR-REPLAY | medium | HYPOTHETICAL (inference) | — (hypothesis H-3) |
| R-POLICY-INCONSISTENT | medium | STANDARDS-DEFINED | — (Table 4.1) |

## Invariants (tested in `tests/security/test_invariants.py`)
- No secret-shaped material appears in any output, for any fixture.
- Every inference finding has evidence class `HYPOTHETICAL`.
- Unavailable/unknown fields are never fabricated into concrete values.
- Results are JSON-serializable; rejected records are excluded from counts.

## Package layout
- `tetra_sec/schema.py` — schema load + validation (jsonschema or fallback) + redaction.
- `tetra_sec/events.py` — event model + fail-closed JSONL loader.
- `tetra_sec/engine.py` — summaries, transitions, rules, findings.
- `tetra_sec/report.py` — text / JSON rendering.
- `tetra_sec/cli.py` — `analyze` / `validate` commands.

Schema: [`../../docs/security/catalog/schema/security_event.schema.json`](../../docs/security/catalog/schema/security_event.schema.json)
(see [`../../docs/security/INTEGRATION_CONTRACT.md`](../../docs/security/INTEGRATION_CONTRACT.md) for Track A/B integration).
