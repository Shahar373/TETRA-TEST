# Track C ↔ Tracks A/B Integration Contract

Defines the **stable interface** by which Track A (osmo-tetra/tetra-kit, DSP,
receiver) and Track B (ETSI bit-level decode) feed the Track C passive security
analysis engine — **without** depending on Track C's internal cryptographic
implementation, and without Track C depending on A/B internals.

Status: **proposed, v1.0.0.** Coordinate changes via this document; do not edit
Track A/B code from Track C.

---

## 1. The boundary

```
 Track A (RF/DSP, framing) ─┐
                            ├─► normalized protocol records ─► [ADAPTER] ─► security_event JSONL ─► Track C engine
 Track B (ETSI decode)  ────┘                                   (A/B side)        (v1.0.0 schema)      (offline)
```

- The **only** coupling is the **security-event JSONL** record
  ([`catalog/schema/security_event.schema.json`](catalog/schema/security_event.schema.json),
  `schema_version: "1.0.0"`).
- Track C consumes records; it never calls into A/B and never needs their crypto.
- A/B never need Track C's crypto. They emit *observations*; Track C classifies.
- The adapter (A/B→event) lives on the A/B side (or a shared `adapters/` later),
  so Track C stays decode-agnostic.

## 2. Direction of data & responsibilities

| Producer (A/B) MUST | Consumer (Track C) MUST |
|---------------------|--------------------------|
| Emit one JSON object per line (JSONL), valid against schema v1.0.0. | Fail-closed on invalid records; never crash a run. |
| Set `validation_status` = `observed` for on-air facts, `inferred` for derived, `unavailable` otherwise. | Cap any finding built on an `inferred` event at evidence class `HYPOTHETICAL`. |
| Set encrypted/undeterminable fields to `unavailable` (or omit) and list them in `fields_unavailable`. | Report `unavailable` fields as such; never fabricate a value. |
| **Never** include secret key material (schema forbids `key_value`/`key_bytes`/`secret`/`plaintext_key`). | Redact any rejected record's content from reports. |
| Put only obfuscated identities (ESI/SSI) in `security_context.obfuscated_identity`; set `lab_key_available` only in an authorized lab. | Never resolve identities unless `lab_key_available` is true. |

## 3. Field-mapping guidance (TETRA → event)

| Event field | Source on air (A/B) | Notes |
|-------------|---------------------|-------|
| `security_class` | SYSINFO / broadcast (cl.6.2.0) | `1/2/3`; `unavailable` if not decoded. |
| `algorithm_id` | KSG number (cl.6.3.1) / MAC RESOURCE enc-mode | map KSG number → `TEA1..TEA7`; E2EE id if signalled. |
| `encryption_state` | MAC header enc flags | `cleartext`/`encrypted`; `sealed` for OTAR key material; `e2ee` if payload is E2EE. |
| `security_event_type` | PDU type | authentication (cl.4.4), otar (cl.4.5), class_change (cl.4.5.6), traffic, sds, enable_disable (cl.5). |
| `authentication_state` | D-AUTH PDUs (cl.4.4) | `in_progress/success/failure/skipped`. `skipped` only if genuinely observed. |
| `key_version_metadata` | D-CK CHANGE DEMAND / OTAR PDUs (cl.4.5.5) | SCKN/SCK-VN/GCKN/GCK-VN/CCK-id. **Identifiers/versions only — no key bytes.** |
| `key_type` | OTAR / key-in-use notifications | SCK/CCK/GCK/… per cl.4.2. |
| `supported_aie_algorithms` | SYSINFO advertised algorithms | drives multi-cipher checks (CVE-2025-52943). |
| `security_context.{mni,la,cell}` | broadcast network/cell ids | synthetic in lab; real only with authorization. |
| `evidence_reference` | optional | e.g. the PDU/clause the record came from. |

A record that A/B cannot populate confidently should set the field to
`unavailable` and add it to `fields_unavailable` — this is *more* useful to
Track C than a guess, because the engine reports availability explicitly.

## 4. Versioning policy

- `schema_version` is semantic. Track C accepts exactly the versions it declares
  (currently `1.0.0`); unknown versions are **rejected**, not best-guessed.
- Additive, backward-compatible fields bump the **minor**; the engine ignores
  unknown-but-permitted fields only when the schema is relaxed to allow them.
  Today the schema is `additionalProperties: false`, so new fields require a
  schema change agreed here (prevents silent, unvalidated data).
- Breaking changes bump the **major** and require a new engine acceptance entry.

## 5. Example record (synthetic)

```json
{"schema_version":"1.0.0","event_id":"a-00012","source":"track_a",
 "security_event_type":"otar","security_class":"3","encryption_state":"sealed",
 "key_type":"SCK","key_version_metadata":{"sckn":5,"sck_vn":3},
 "security_context":{"mni":"LAB-001","la":"1","cell":"A"},
 "validation_status":"observed","confidence":"high",
 "evidence_reference":"TS 100 392-7 cl.4.5.2","fields_unavailable":["sealed_key_bytes"]}
```

## 6. Adapter contract (A/B side), sketch

```
for pdu in track_b.decoded_pdus(frame_stream):     # Track B supplies decoded PDUs
    ev = map_pdu_to_security_event(pdu)            # adapter (A/B side)
    assert "key_value" not in ev                   # never emit key material
    emit_jsonl(ev)                                 # append one line
# Track C, separately and offline:
#   python3 -m tetra_sec.cli analyze events.jsonl
```

## 7. Non-goals / guarantees

- Track C performs **no** RF or live-network action; feeding it is the only
  integration. It will not request decryption, keys, or active capability from
  A/B.
- Track C's findings are advisory analysis over observations; they do not gate
  A/B behaviour.
- If A/B need a richer taxonomy (new `security_event_type`, new key types),
  propose it here first; the schema and engine are updated together with tests.
