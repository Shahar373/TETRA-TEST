# Passive Observability Matrix (Track C)

This matrix formalizes **what a passive air-interface observer can and cannot
learn** about a TETRA network, so that the analysis engine never asserts more
than the evidence supports. It is the operational form of the terminology
discipline in [`../../research/security/RESEARCH_BOUNDARIES.md`](../../research/security/RESEARCH_BOUNDARIES.md).

Six categories (the required taxonomy):

1. **OPEN** — transmitted openly (cleartext on air).
2. **PROTECTED** — transmitted in protected (encrypted/sealed) form.
3. **DERIVED** — derived locally by endpoints, not transmitted.
4. **NEVER-OTA** — never transmitted over the air at all.
5. **LAB-KEY-ONLY** — recoverable from the air **only** with authorized
   laboratory keys (i.e. the lab legitimately holds the relevant key).
6. **NOT-PASSIVE** — not reliably inferable from passive observation (needs
   active interaction, out-of-band knowledge, or is policy/implementation state).

> A passive observer is assumed to be a lawful lab receiver on lab-owned
> spectrum. "LAB-KEY-ONLY" means the lab applies a key it already owns to its own
> recording; it is **not** key recovery.

---

## 1. Master matrix

| # | Information item | Category | Source clause / note |
|---|------------------|----------|----------------------|
| 1 | Security class of a cell | **OPEN** | cl. 6.2.0 (broadcast) |
| 2 | KSG number / AIE algorithm in use | **OPEN** | cl. 6.3.1; MAC RESOURCE enc-mode |
| 3 | SCKN, SCK-VN, GCKN, GCK-VN, GSKO-VN, CCK-id | **OPEN** | cl. 4.2.4/4.5.5/4.5.7 (key identifiers/versions) |
| 4 | Target AIE algorithm for an OTAR'd key | **OPEN** | cl. 4.2.4.0c |
| 5 | Presence/timing of authentication exchanges | **OPEN** | cl. 4.4 (PDUs visible) |
| 6 | Presence/timing/type of OTAR transactions | **OPEN** | cl. 4.5 |
| 7 | Class-change / enable-disable signalling | **OPEN** | cl. 4.5.6 / 5 |
| 8 | ESI (obfuscated short identity) on air | **OPEN** (but obfuscated) | cl. 4.2.6 — see item 20 |
| 9 | RAND1 / RAND2 / RS challenge values | **OPEN** | cl. 4.4 (challenges are sent) |
| 10 | RES/XRES response values | **OPEN** | cl. 4.4 |
| 11 | Sealed SCK/CCK/GCK/GSKO bytes | **PROTECTED** | cl. 4.5 (sealed under KEK) |
| 12 | AIE-encrypted voice/data/signalling | **PROTECTED** | cl. 6.4 |
| 13 | E2EE-encrypted media payload | **PROTECTED** | vendor/TCCA (opaque to SwMI) |
| 14 | DCK / DCKX | **DERIVED** | cl. 4.2.1 (both ends derive; not sent) |
| 15 | MGCK / MGCKX, ECK | **DERIVED** | cl. 4.2.2 / 4.2.7 |
| 16 | KS / KS′ | **DERIVED** (in AuC→BS, not on air) | cl. 4.1 |
| 17 | K (authentication key), K2 | **NEVER-OTA** | cl. 4.1.5 (never leaves AuC) |
| 18 | Plaintext SCK/CCK/GCK/GSKO | **NEVER-OTA** | always sealed in transit |
| 19 | AIE plaintext, given lab holds ECK/DCK/SCK | **LAB-KEY-ONLY** | lab applies owned key to own recording |
| 20 | Real ITSI/SSI behind an ESI | **LAB-KEY-ONLY** (if lab holds CCK/SCK) *or* **NOT-PASSIVE** (otherwise) | cl. 4.2.6; CVE-2022-24403 concerns the *weakness*, not routine passive deanon |
| 21 | Whether an MS accepted/activated a key | **NOT-PASSIVE** | ack may be encrypted/absent |
| 22 | Actual crypto period / rotation policy | **NOT-PASSIVE** | policy, cl. 4.2.2 "security policy of the SwMI" |
| 23 | Whether re-authentication occurred on roam | **NOT-PASSIVE** | implementation-dependent |
| 24 | E2EE algorithm identity (e.g. ID 135) | **OPEN** *if signalled* / else **NOT-PASSIVE** | vendor; `[MB-2T2B]` names algorithm ID 135 |
| 25 | Underlying E2EE / AIE secret keys | **NEVER-OTA** + **NOT-PASSIVE** | not recoverable passively |

---

## 2. The hard lines (what the engine must never claim)

- **Seeing sealed key material (11) ≠ having the key (18/17).** The engine emits
  `encryption_state = sealed` and elides bytes; it never emits a key value.
- **Seeing an ESI (8) ≠ knowing the subscriber (20).** Without a lab-held CCK/SCK
  the engine reports the *obfuscated* identity only. CVE-2022-24403 shows the
  obfuscation is *reversible by design weakness*, but routine passive
  deanonymization is still `NOT-PASSIVE` unless the lab holds the key or performs
  the documented attack (out of scope here).
- **Seeing AIE ciphertext (12) ≠ decoding it (19).** Only `LAB-KEY-ONLY`, and
  only if the lab owns the key. The engine reports ciphertext as `unavailable`
  for content, never a guessed plaintext.
- **Seeing a challenge (9) ≠ predicting it.** CVE-2022-24400 requires *predicting*
  RAND2; observing it after the fact is not prediction. `NOT-PASSIVE` for the
  predictive capability.
- **Algorithm observable (2) ≠ key strength known for that traffic.** The engine
  may flag a weak algorithm (e.g. TEA1) as a *configuration risk*, tagged
  `SOURCE-DOCUMENTED`, without claiming any specific traffic was decrypted.

## 3. Mapping to engine fields

| Matrix category | Engine `encryption_state` / handling |
|-----------------|--------------------------------------|
| OPEN | value populated, `encryption_state = cleartext` |
| PROTECTED (AIE/E2EE media) | `encryption_state = encrypted`, content `unavailable` |
| PROTECTED (sealed key) | `encryption_state = sealed`, key bytes elided |
| DERIVED / NEVER-OTA | field absent; engine must not populate |
| LAB-KEY-ONLY | populated only if fixture marks `lab_key_available = true` |
| NOT-PASSIVE | field `unavailable`; engine may emit a `HYPOTHETICAL` note, never a fact |

Where a field is encrypted or unavailable, the engine reports it as
**unavailable** rather than inferring an unsupported value — this is a tested
invariant (`tests/security/test_observability_invariants.py`).

## 4. Worked examples

1. *Observed:* class-3 cell, KSG number = TEA1, an SCK OTAR with SCKN=5,
   SCK-VN=2. *Engine may assert:* class 3 (OPEN), weak algorithm configuration
   risk (SOURCE-DOCUMENTED, CVE-2022-24402), an OTAR event with those identifiers
   (OPEN metadata), sealed key bytes (PROTECTED). *Engine must not assert:* the
   SCK value, that traffic was decrypted, or the subscriber identity.
2. *Observed:* two AIE algorithms advertised in one cell. *Engine asserts:*
   multi-cipher configuration risk (CVE-2025-52943, SOURCE-DOCUMENTED).
   *Must not assert:* that keys were recovered.
3. *Observed:* E2EE-encrypted voice SDU. *Engine asserts:* `encryption_state =
   encrypted`, E2EE present. *Must not assert:* replay/weak-key unless the
   fixture provides E2EE algorithm-ID metadata; even then it is a *configuration*
   flag, not a decryption claim.
