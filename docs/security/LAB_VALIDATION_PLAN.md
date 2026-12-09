# Laboratory Validation Plan (Track C)

A reproducible experimental framework for evaluating TETRA security properties.
Everything here runs **offline on synthetic data by default**; RF/hardware steps
are explicitly marked **PENDING (hardware)** and require the authorized-lab
conditions in [`../../research/security/RESEARCH_BOUNDARIES.md`](../../research/security/RESEARCH_BOUNDARIES.md).

> **No step in this plan requires attacking, intercepting, or recovering keys
> from any network the lab does not own.** Hardware steps use lab-owned
> equipment, synthetic identities and known test keys.

---

## 1. Data-handling rules (non-negotiable)

- **Never** commit real keys, real subscriber identities, or operational
  recordings to Git. `.gitignore` carries safety-net patterns (`*.key`, `*.pcap`,
  `*_real*.jsonl`, …); they are a backstop, not a licence.
- All committed fixtures are **synthetic** and labelled (`source:
  synthetic_fixture`, `mni: LAB-*`).
- A lab recording that must be analyzed stays outside the repo; only its derived,
  key-free `security_event` JSONL (schema v1.0.0) may be shared, and only if it
  contains no secret material and no real identities (or `lab_key_available`
  handling is explicitly authorized).

## 2. Offline (software) validation — runnable now

| Test set | Command | Expected | Evidence |
|----------|---------|----------|----------|
| AES-128 KAT | `make -C src/security test` | 13/13 pass; AES matches FIPS-197 App.B & C.1 | SOFTWARE-VERIFIED |
| Weakness-class property models (C) | same binary | key-reduction, keystream-reuse, malleability, replay all pass | toy property |
| KSG refusal | same binary | TEA1..TEA7 report UNSUPPORTED | by construction |
| Engine schema/fail-closed | `python3 -m pytest tests/security -q` | all pass | SOFTWARE-VERIFIED |
| Engine findings vs fixtures | same | healthy=0, risky≥6, e2ee weak=critical | SOFTWARE-VERIFIED |
| Property tests (seeded) | same | invariants hold over thousands of inputs | SOFTWARE-VERIFIED |
| Parser fuzz | `python3 tools/security/fuzz_parser.py 4000 1337` | 0 failures | SOFTWARE-VERIFIED |
| Reproducible report | `python3 tools/security/research_report.py` | deterministic report | — |

### Positive and negative vectors
- **Positive:** `class3_healthy.jsonl` (strong config ⇒ no findings),
  AES KAT vectors (`testdata/security/vectors/aes128_fips197.txt`).
- **Negative:** `multi_cipher_risky.jsonl` (weak config ⇒ findings),
  `malformed.jsonl` (bad input ⇒ fail-closed), `unavailable_fields.jsonl`
  (encrypted fields ⇒ reported unavailable, never guessed).

## 3. Registering a lawful cipher reference (optional, software)

If a lab lawfully holds a TEA reference implementation and known-answer vectors:

1. Implement a `ksg_keystream_fn` backend and `ksg_register_backend(KSG_TEAx, fn)`.
2. Add the lab's KAT vectors under `testdata/security/vectors/` (key-free: these
   are *test* keys and *test* vectors, by definition public to the lab).
3. Extend the C harness to run those KATs. Until then the slot stays UNSUPPORTED.

Track C does **not** ship such a backend and does not reproduce the primitives.

## 4. Hardware validation — PENDING (authorized lab)

Each card maps to a hypothesis in [`RESEARCH_HYPOTHESES.md`](RESEARCH_HYPOTHESES.md).
All require lab-owned SwMI/MS/SDR, synthetic identities, known keys.

### Card L-1 — DCK-to-zero shape (H-2 / CVE-2022-24400) — PENDING
- **Setup:** lab SwMI + MS configured for unilateral auth; a device whose
  challenge PRNG is controllable/predictable in the lab.
- **Procedure:** drive unilateral auth with a predicted RAND; observe whether the
  resulting session behaves as DCK=0 (via lab-held keys on lab traffic).
- **Positive control:** mutual auth should not collapse.
- **Pass/fail:** matches the `auth_state_machine` model predictions.
- **Promotes to:** `LAB-OBSERVATION`.

### Card L-2 — OTAR replay acceptance (H-3) — PENDING
- **Setup:** lab SwMI performing SCK OTAR to a lab MS.
- **Procedure:** replay a previously captured (synthetic) OTAR with a
  non-increasing SCK-VN; observe whether the MS accepts it.
- **Pass/fail:** engine flags it (already does, offline); hardware confirms
  acceptance/rejection (acceptance is otherwise NOT-PASSIVE).

### Card L-3 — AIE keystream-reuse fix efficacy (H-7 / MBPH-2025-001) — PENDING
- **Setup:** radios with and without the 2023 firmware fix, lab base station.
- **Procedure:** offline-first — diff V4.1.1 vs V4.2.1 cl.6 IV construction
  (needs V4.1.1 body); then, on lab hardware, assess whether induced reuse is
  still possible on patched radios **using lab-owned traffic only**.
- **Note:** no attack tooling is distributed; this is an efficacy assessment of a
  defensive patch in a closed lab.

### Card L-4 — Multi-cipher key binding (H-4 / CVE-2025-52943) — PENDING
- **Setup:** lab SwMI advertising ≥2 AIE algorithms.
- **Procedure:** confirm (with lab-held keys) whether the SCK/CCK is shared
  across algorithms, i.e. whether the engine's R-MULTI-CIPHER precondition holds
  for this implementation.

### Card L-5 — ESI reversibility (H-9 / CVE-2022-24403) — PENDING
- **Setup:** lab cell with synthetic identities and lab-held CCK/SCK.
- **Procedure:** confirm the documented reversibility *conceptually* with lab
  keys; **no deanonymization tooling is produced** and no real identities used.

## 5. Promotion rules (evidence hygiene)

- A card result only moves a hypothesis to `LAB-OBSERVATION` when performed in
  the authorized lab with the controls above and recorded with the setup.
- `VERIFIED-FINDING` requires both a `LAB-OBSERVATION` and agreement with the
  offline model/engine.
- Hardware results are recorded in `RESEARCH_HYPOTHESES.md` with the lab
  conditions; **software simulation is never reported as hardware validation.**

## 6. Current hardware status

**None performed.** No `LAB-OBSERVATION` or `VERIFIED-FINDING` exists yet. All
cards above are **PENDING (hardware)**; the V4.1.1 clause-diff for L-3 is
**PENDING (source)**.
