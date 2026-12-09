# Research Hypothesis Register (Track C, Phase C5)

Independent security research is not limited to re-documenting published issues.
This register tracks hypotheses about TETRA security with explicit status, so an
idea is never silently promoted to a finding.

**Status taxonomy (required):**

| Status | Meaning |
|--------|---------|
| `HYPOTHESIS` | A reasoned idea, not yet validated. |
| `DOCUMENTED-WEAKNESS` | Established by a public source/standard (not our own reproduction). |
| `LAB-OBSERVATION` | Reproduced on authorized lab hardware with known keys. |
| `VERIFIED-FINDING` | Independently verified security finding (lab + analysis agree). |
| `REJECTED` | Investigated and found not to hold. |

**As of this snapshot, nothing is `LAB-OBSERVATION` or `VERIFIED-FINDING`**
(no hardware yet). Items validated only in software are `HYPOTHESIS` with a
`software-verified property` note — software verifies a *property/model*, never
the real-world claim.

Each entry: statement · underlying assumption · validation method · lab
requirements · results · limitations · alternative explanations · status.

---

## H-1 — Security class is independent of cipher strength
- **Statement:** A network's security class (1/2/3) implies nothing about the
  confidentiality strength of its AIE, because the TEA algorithm is selected
  independently (KSG number).
- **Assumption:** Class and KSG selection are orthogonal in the standard.
- **Validation:** Standards reading (cl.4.0 vs 6.3.1); engine treats the fields
  as orthogonal; test that a class-3 + TEA1 fixture still raises R-WEAK-ALGO.
- **Lab req:** none.
- **Results:** Confirmed in the standard (Table 4.1 + cl.6.3.1); engine encodes
  it; `test_engine_findings` covers a class-3/TEA1 case.
- **Limitations:** A documentation/architecture claim, not an attack.
- **Alt. explanations:** none material.
- **Status:** `DOCUMENTED-WEAKNESS` (mischaracterization risk), software-encoded.

## H-2 — Unilateral auth + predictable RAND ⇒ DCK = 0 (CVE-2022-24400 shape)
- **Statement:** In unilateral authentication, if the active challenge is
  predictable the derived DCK can be forced to zero; mutual auth resists a
  single predicted RAND.
- **Assumption:** DCK = TB4(DCK1,DCK2) with the unused half zeroed in unilateral
  auth (cl.4.2.1.2); a predicted RAND controls the active half.
- **Validation:** State-machine model (`auth_state_machine.py`) + invariants;
  property test over random runs.
- **Lab req:** a device with a weak challenge PRNG (cf. CVE-2022-26943) to make
  RAND predictable — **PENDING (hardware)**.
- **Results:** Model reproduces DCK=0 only under the modelled weakness; mutual
  auth never collapses (`test_auth_state_machine`).
- **Limitations:** Toy TB4; models the *shape*, not the real derivation.
- **Alt. explanations:** real TB4 might combine halves so a single zero half
  does not zero DCK — the standard's unilateral zeroing argues otherwise, but
  this needs the real primitive to settle.
- **Status:** `DOCUMENTED-WEAKNESS` (CVE-2022-24400), software-model only.

## H-3 — Implementations that don't enforce SCK-VN monotonicity accept replayed OTAR
- **Statement:** Because the standard leaves "valid SCK-VN" determination out of
  scope (cl.4.2.4.0b), an implementation that doesn't reject non-increasing
  SCK-VN for a given SCKN will accept a replayed SCK OTAR.
- **Assumption:** replay protection is implementation-defined.
- **Validation:** engine rule `R-OTAR-REPLAY` flags non-increasing (SCKN,SCK-VN)
  as replay-suspect; lab replay of a captured (synthetic) OTAR.
- **Lab req:** SwMI + MS that can be driven through OTAR — **PENDING (hardware)**.
- **Results:** engine flags the modelled case (`multi_cipher_risky` r5/r6).
- **Limitations:** passive detection only; cannot confirm the MS *accepted* it
  (acceptance is NOT-PASSIVE — see observability matrix).
- **Alt. explanations:** a benign retransmission (cl.4.5.12) looks similar.
- **Status:** `HYPOTHESIS`.

## H-4 — Multi-cipher cells with a shared network key collapse to the weakest cipher
- **Statement:** If SCK/CCK is shared across AIE algorithms, the confidentiality
  of the whole cell is bounded by its weakest supported cipher.
- **Assumption:** key reuse across algorithms (per CVE-2025-52943).
- **Validation:** engine `R-MULTI-CIPHER`; property reasoning.
- **Lab req:** multi-cipher SwMI — **PENDING (hardware)**.
- **Results:** engine raises CRITICAL when a weak cipher is among the supported
  set.
- **Limitations:** the exact key-binding across algorithms is implementation
  detail we have not confirmed per-vendor.
- **Alt. explanations:** a correct implementation might key each algorithm
  separately (then the hypothesis is `REJECTED` for that implementation).
- **Status:** `DOCUMENTED-WEAKNESS` (CVE-2025-52943).

## H-5 — Stream-cipher AIE without a MAC is bit-flip malleable (any TEA)
- **Statement:** Lacking integrity, AIE permits controlled plaintext bit flips
  regardless of cipher.
- **Validation:** `property_models.c` + `test_properties.py` malleability class.
- **Lab req:** none for the property; lab for end-to-end on real frames.
- **Results:** software-verified as a general property.
- **Limitations:** a *property* of XOR stream ciphers; does not quantify
  framing/CRC obstacles on a real link.
- **Alt. explanations:** a link-layer MAC (set-B MAE) would block it.
- **Status:** `DOCUMENTED-WEAKNESS` (CVE-2022-24404), software-verified property.

## H-6 — Keystream reuse from a public IV leaks plaintext XOR (any TEA)
- **Statement:** If the KSG IV is forced to repeat, two ciphertexts leak the XOR
  of their plaintexts.
- **Validation:** `property_models.c` + property test.
- **Results:** software-verified property. Real induction of reuse is the
  CVE-2022-24401 active step — **not** built here.
- **Limitations:** property only; no attack tooling.
- **Status:** `DOCUMENTED-WEAKNESS` (CVE-2022-24401), software-verified property.

## H-7 — The deployed 2023 AIE fix may not change the IV's dependence on public time
- **Statement:** If the V4.2.1 cl.6 KSG IV still derives from publicly broadcast
  time/frame parameters, a firmware fix that doesn't remove that dependence
  cannot prevent induced keystream reuse — consistent with MBPH-2025-001.
- **Assumption:** MBPH-2025-001's claim that the fix is ineffective.
- **Validation:** **offline** reading of V4.2.1 cl.6.4 IV construction vs the
  fix description; no attack. Compare V4.1.1 vs V4.2.1 IV text (needs V4.1.1 body).
- **Lab req:** patched radios to confirm — **PENDING (hardware)**; and the
  V4.1.1 body (**PENDING (source)**).
- **Results:** V4.2.1 cl.6 confirms the IV mixes CN/CC/LA-id and frame/time
  (observed). Whether the "fix" is at the IV or elsewhere is **UNKNOWN**.
- **Limitations:** we have not seen the fix's technical detail.
- **Alt. explanations:** the fix may authenticate the time broadcast rather than
  change the IV.
- **Status:** `HYPOTHESIS`.

## H-8 — Set-A / set-B version skew creates interoperability-driven downgrade risk
- **Statement:** Because the Air Interface (EN 300 392-2 V3.8.1, 2016) predates
  TEA set B / X-keys while TS 100 392-7 V4.2.1 adds them, mixed-vintage estates
  may negotiate down to set A (and thus to weak ciphers) for interoperability.
- **Assumption:** backward-compatible negotiation prefers broad support.
- **Validation:** engine class/encryption downgrade transitions; standards
  reading of Annex D (transition between set-A algorithms).
- **Lab req:** mixed set-A/set-B estate — **PENDING (hardware)**.
- **Results:** engine detects downgrades (transitions) in fixtures.
- **Limitations:** negotiation policy is implementation/configuration specific.
- **Alt. explanations:** a well-configured network forbids downgrade.
- **Status:** `HYPOTHESIS`.

## H-9 — ESI deanonymization needs only key material or a few known pairs
- **Statement:** The ESI (TA61) obfuscation is reversible given the SCK/CCK or a
  few known identity pairs (CVE-2022-24403).
- **Validation:** standards (cl.4.2.6) + CVE; **no deanonymization tooling is
  built** (out of scope — observability matrix item 20 is LAB-KEY-ONLY/NOT-PASSIVE).
- **Lab req:** lab-held CCK/SCK + synthetic identities — **PENDING (hardware)**.
- **Results:** documented only.
- **Limitations:** we deliberately do not implement the reversal.
- **Status:** `DOCUMENTED-WEAKNESS` (CVE-2022-24403).

## H-10 — E2EE and AIE fail independently
- **Statement:** E2EE findings (2025) are not mitigated by AIE and vice versa;
  the two planes must be assessed separately.
- **Validation:** architecture model + engine (E2EE rules independent of AIE
  rules); source (`[MB-2T2B]`).
- **Results:** encoded in the engine (separate E2EE rules) and architecture doc.
- **Status:** `DOCUMENTED-WEAKNESS`.

---

## Rejected / null results
- *(none yet)* — as hypotheses are tested, those that do not hold are recorded
  here with the evidence that rejected them, to avoid re-investigation.

## Candidate next experiments (offline-first)
1. Parse the **V4.1.1** body and produce a true clause-diff vs V4.2.1 (settles
   H-7/H-8 provenance).
2. Extend the engine with a **negotiation/downgrade model** fixture family (H-8).
3. Obtain the USENIX 2023 paper + 2025 whitepaper to raise several items from
   `DOCUMENTED-WEAKNESS` toward independent verification.
4. Define lab test cards (LAB_VALIDATION_PLAN) for H-2, H-3, H-7 so they can move
   to `LAB-OBSERVATION` when hardware is available.
