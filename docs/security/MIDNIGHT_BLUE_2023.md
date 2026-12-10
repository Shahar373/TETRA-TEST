# TETRA:BURST (2023) — Vulnerability Knowledge Base

Primary sources: `[MB-BURST]` (midnightblue.nl/research/tetraburst),
`[MB-AUTHFLAWS]` (blog), `[MB-RETETRA]` (device findings), and the NVD records
`[NVD-24400..24404]` (verified via NVD JSON API 2026-12-09). Research by Midnight
Blue; disclosed via NCSC-NL; presented at USENIX Security 2023 / Black Hat USA
2023 / DEF CON 31. CNA for all five CVEs: **cert@ncsc.nl**.

Evidence: CVE descriptions/scores are `SOURCE-DOCUMENTED` (NVD). Applicability
notes are `SOURCE-DOCUMENTED` (Midnight Blue). **Nothing here is LAB-VERIFIED by
Track C.**

> **Scope discipline.** "Affects all TETRA networks" vs "TEA1 only" is taken
> verbatim from the sources; we do **not** generalize beyond what they state.

---

## The five core CVEs

### CVE-2022-24400 — DCK-to-zero (authentication)
- **NVD description:** a flaw in the TETRA authentication procedure lets a MITM
  that can **predict the MS challenge RAND2** set the session key **DCK to zero**.
- **Mechanism (TB4 / unilateral-auth):** DCK = TB4(DCK1,DCK2); in unilateral auth
  one part is zero by design (cl.4.2.1.2). Predicting RAND2 drives the derivation
  to DCK=0.
- **Affected mechanism:** authentication / DCK key distribution (TAA1, TB4).
- **Threat model:** **Active** (MITM). **Applies to:** TETRA standard, all
  versions (NVD). Not in the lab-validated list on `[MB-BURST]`.
- **Impact:** `[MB-BURST]`: *not* a full MitM; allows **uplink interception** and
  access to post-authentication functionality (key pinning).
- **CVSS:** NVD(NIST) **5.9 MEDIUM** `AV:A/AC:H/PR:N/UI:N/S:U/C:L/I:H/A:N`;
  CERT-NL **7.5 HIGH** `.../C:H/I:H/A:H`. **CWE:** NIST CWE-639; CERT-NL CWE-807.
- **Class applicability:** affects DCK, i.e. **class 3**. **E2EE:** unaffected.
- **Mitigation:** firmware patch; OPSEC. **Detection:** "hard" (`[MB-BURST]`).

### CVE-2022-24401 — AIE keystream reuse / decryption oracle
- **NVD description:** adversary-induced **keystream re-use** on AIE traffic using
  **any TEA** KSG; an active adversary manipulates the **unauthenticated TDMA
  frame counters / network time** the infrastructure broadcasts, forcing reuse;
  crafted messages recover keystream for arbitrary frames.
- **Root cause:** KSG IV built from **public, unauthenticated** time/frame
  parameters (cl.6; IV mixes CN,CC,LA-id + time).
- **Affected mechanism:** AIE keystream (cipher-agnostic). **Threat model:**
  **Active.** **Applies to:** all TETRA networks.
- **Impact:** decryption oracle → real-time decryption, harvest-now-decrypt-later,
  message injection (combined with -24404), on **all non-E2EE** traffic
  **regardless of TEA cipher**.
- **CVSS:** NVD(NIST) **8.1 HIGH** `AV:A/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N`; CERT-NL
  **8.8 HIGH**. **CWE:** NIST CWE-639; CERT-NL **CWE-323** (reuse of nonce/key).
- **Class applicability:** class 2 and class 3 (any AIE). **E2EE:** protects
  payload but see 2025 MBPH-2025-001 — the fix is reported ineffective.
- **Mitigation:** firmware patch; renew keys frequently. **Lab-validated** by MB.

### CVE-2022-24402 — TEA1 key reduction (80→32 bits)
- **NVD description:** the **TEA1** keystream generator's key-register
  initialization **"compresses the 80-bit key to only 32 bits"** for keystream
  generation. `[MB-BURST]` FAQ: *"a computational step which serves no other
  purpose than to reduce the key's effective entropy"* → "backdoor".
- **Affected mechanism:** TEA1 cipher **only**. **Threat model:**
  **Passive / active** (brute force the 32-bit key, then decrypt). **Applies to:**
  TEA1 networks only.
- **Impact:** full break of TEA1 confidentiality; treat TEA1 "equivalent to
  cleartext". Brute-force "in minutes on consumer hardware".
- **CVSS:** NVD(NIST) **7.5 HIGH** `AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:H/A:N`; CERT-NL
  **8.8 HIGH**. **CWE:** NIST CWE-307; CERT-NL **CWE-334** (small space of random
  values).
- **Class applicability:** any class using TEA1 (class independent). **E2EE:**
  mitigates (MB mitigation column: "Use E2EE"). **Lab-validated** by MB.
- **Detection:** "impossible" passively (`[MB-BURST]`).

### CVE-2022-24403 — identity obfuscation (TA61) reversible → deanonymization
- **NVD description:** the **TA61** identity-encryption function uses a 64-bit
  value **derived exclusively from the SCK**; **three known identity pairs**
  suffice to recover it and then encrypt/decrypt arbitrary identities.
- **Affected mechanism:** ESI / identity protection (TA61, cl.4.2.6). **Threat
  model:** **Passive** (deanonymize/track). **Applies to:** TETRA standard (TA61).
- **Impact:** user deanonymization and tracking.
- **CVSS:** NVD(NIST) **4.3 MEDIUM** `AV:A/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N`
  (CERT-NL same). **CWE:** CWE-327 (broken/risky crypto).
- **Class applicability:** class 2 (SCK-based ESI) and class 3 (CCK-based). **E2EE:**
  unaffected (identity is a link-layer concern). **Lab-validated** by MB.
- **Mitigation:** migrate to **TAA2** (long-term); OPSEC. **Detection:**
  "impossible" passively.

### CVE-2022-24404 — no AIE ciphertext integrity → malleability
- **NVD description:** **lack of cryptographic integrity check** on AIE traffic;
  because a stream cipher is used, an active adversary can manipulate cleartext
  **bit by bit**.
- **Affected mechanism:** AIE ciphertext integrity (cipher-agnostic). **Threat
  model:** **Active.** **Applies to:** all TETRA networks.
- **Impact:** malicious message injection against all non-E2EE traffic (with
  -24401); loss of authenticity.
- **CVSS:** NVD(NIST) **7.5 HIGH** `AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:H/A:N`; CERT-NL
  **5.9 MEDIUM**. **CWE:** NIST **CWE-354** (missing integrity check); CERT-NL
  CWE-353.
- **Class applicability:** class 2 and class 3. **E2EE:** payload protected, but
  signalling/link still malleable. **Lab-validated** by MB.
- **Mitigation:** firmware patch; renew keys frequently; the set-B **MAE**
  mechanism (V4.2.1 cl.6.7.1.2a) is the standards-track integrity response.

---

## Cross-cutting facts (from the sources)

- `[MB-BURST]`: "Most of the TETRA:BURST vulnerabilities affect **all** TETRA
  networks" — **except CVE-2022-24402 (TEA1 only)**.
- Lab-validated set (MB): 24401, 24404, 24402, 24403. **24400 not** in that list.
- "No hard evidence" of in-the-wild exploitation of these specific issues (FAQ).
- PoC code not released (FAQ).
- **Severity label mismatch:** MB's page labels (24401 Critical, 24402 Critical,
  24404 High, 24403 High, 24400 Low) differ from NVD CVSS. Both recorded; Track C
  treats the NVD CVSS as the citable score and MB labels as the researchers'
  operational severity.

## Device / embedded findings (RE:TETRA, `[MB-RETETRA]`)

Separate vendor catalog (not generalized to the TETRA standard). NVD scores for
these were **not** re-pulled by Track C → severity is MB's label.

| CVE | Vendor / component | Finding (MB label) |
|-----|--------------------|--------------------|
| CVE-2022-25332 | TI OMAP-L138 | SK_LOAD AES timing side channel → key recovery (Critical) |
| CVE-2022-25333 | TI OMAP-L138 | Flawed SK_LOAD authenticity check → code exec in TEE (Critical) |
| CVE-2022-25334 | TI OMAP-L138 | Stack overflow on SK_LOAD signature length → code exec in TEE (Critical) |
| CVE-2022-26941 | Motorola MTM5000 | Format-string in AT+CTGL (High) |
| CVE-2022-26942 | Motorola MTM5000 | Missing pointer validation in trusted module (Critical) |
| CVE-2022-26943 | Motorola MTM5000 | Weak PRNG for auth challenge → aids CVE-2022-24400 (Medium) |
| CVE-2022-27813 | Motorola MTM5000 | Unconfigured memory protection (Medium) |
| CVE-2023-23770/23771 | Motorola EBTS/MBTS | Hard-coded backdoor passwords (Medium) |
| CVE-2023-23772/23773 | Motorola EBTS/MBTS | Firmware authenticity not checked (High) |
| CVE-2023-23774 | Motorola EBTS/MBTS | Debug prompt on unhandled exception (High) |

> **CVE-2022-26943** is notable: a weak challenge PRNG makes **RAND2
> predictable**, which is the precondition for **CVE-2022-24400**. This is the
> concrete device-level enabler of the DCK-to-zero attack.

See [`MIDNIGHT_BLUE_2025.md`](MIDNIGHT_BLUE_2025.md) for the 2025 campaign and
[`VULNERABILITY_MATRIX.csv`](VULNERABILITY_MATRIX.csv) for the structured table.
