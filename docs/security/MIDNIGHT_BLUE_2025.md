# 2TETRA:2BURST (2025) — Vulnerability Knowledge Base

Primary source: `[MB-2T2B]` (midnightblue.nl/research/2tetra2burst, page dated
Aug 2025) and `[MB-AUTHFLAWS]`. Research by Midnight Blue; presented Black Hat
USA 2025 ("2 Cops 2 Broadcasting: TETRA End-To-End Under Scrutiny", 2025-08-07)
and WHY2025. Disclosure coordinated over ~6 months.

> **Critical evidence caveat.** As of **2026-12-09** the CVE IDs
> CVE-2025-52940…-52944 returned **zero results from the NVD JSON API** and no
> record on cve.org / cveawg.mitre.org (404). Their **content is
> `SOURCE-DOCUMENTED` from the Midnight Blue page only**; the ID→content binding
> is **not yet confirmed by a CVE authority**. `MBPH-2025-001` has **no CVE at
> all** (vendor placeholder). Severities are MB's labels (no CVSS published).
> Track C will upgrade these to NVD-confirmed when they publish (tracked in
> `SOURCE_REGISTRY.md`).

> **Vendor-scope caveat (MB's own words).** The E2EE findings reverse-engineer
> **Sepura Embedded E2EE**. MB: "All E2EE vulnerabilities apply to Sepura
> Embedded E2EE, and **may or may not** apply to other TETRA E2E solutions." They
> have not assessed others but think it "likely" similar issues exist. Track C
> does **not** generalize E2EE findings to all networks.

---

## The 2025 findings

### CVE-2025-52940 — E2EE voice replay/injection
- **Description (MB):** TETRA E2EE encrypted **voice** streams are vulnerable to
  **replay**; an attacker **without the key** can inject arbitrary voice streams
  that recipients play back as authentic.
- **Mechanism:** loss of authenticity on E2EE voice (no replay binding).
- **Threat model:** **Active.** **Severity (MB):** Low. **Impact:** loss of
  authenticity. **Plane:** E2EE (Sepura). **AIE:** AIE makes it "more complex"
  but does not fully prevent it on most configurations.
- **Mitigation (MB):** migrate / application-layer protection.

### CVE-2025-52941 — weakened E2EE key (algorithm ID 135, 128→56 bits)
- **Description (MB):** E2EE **algorithm ID 135** refers to an **intentionally
  weakened AES-128**; traffic keys are 128-bit on the wire but provide **56-bit
  effective** security → brute-forceable.
- **Mechanism:** key-entropy reduction (analogous *property* to TEA1's 80→32).
- **Threat model:** **Passive / active.** **Severity (MB):** Critical. **Impact:**
  loss of confidentiality/integrity. **Plane:** E2EE. MB: even non-Sepura E2EE
  users "should check for the 56-bit variant".
- **Track C model:** `SOFTWARE-VERIFIED` *property* — real AES-128 (FIPS-197
  validated) + a wrapper fixing 72 key bits → 56 effective bits; demonstrates the
  search-space collapse. **Does not** reproduce Sepura.

### CVE-2025-52942 — E2EE SDS replay
- **Description (MB):** E2EE TETRA **SDS** (short data) messages have **no replay
  protection** → replayable to humans or machines; "serious where E2EE SDS
  carries control data".
- **Threat model:** **Active.** **Severity (MB):** Low. **Impact:** loss of
  authenticity. **Plane:** E2EE.
- **Mitigation (MB):** migrate / app-layer protection; compensating control =
  monitor out-of-order SDS sequence numbers.

### CVE-2025-52943 — multi-cipher network key reuse
- **Description (MB):** networks supporting **multiple AIE algorithms** are
  vulnerable to key recovery because the **SCK/CCK network key is identical
  across all supported algorithms**. If TEA1 is supported, a TEA1 key recovered
  via **CVE-2022-24402** decrypts/injects TEA2/TEA3 traffic.
- **Mechanism:** key-separation failure across ciphers (see
  [`KEY_LIFECYCLE.md`](KEY_LIFECYCLE.md) §4).
- **Threat model:** **Passive / active.** **Severity (MB):** Critical. **Impact:**
  loss of confidentiality/integrity. **Plane:** AIE (standard-level).
- **Mitigation (MB):** **disable TEA1 entirely and rotate all AIE keys**; a
  TEA1+TEA3 dual-cipher mitigation alone still lets the TEA3 key be "trivially
  recovered".

### CVE-2025-52944 — no message authentication → injection
- **Description (MB):** the TETRA protocol **lacks message authentication**, so
  arbitrary voice/data can be injected **regardless of whether client
  authentication is enforced**. Radios accept **unencrypted downlink** even on
  encrypted networks; uplink injection needs keystream recovery.
- **Relation to 2023:** `[MB-AUTHFLAWS]` says this was reported in 2023 but only
  **assigned CVE-2025-52944 after a practical demonstration** (Motorola MTM5400 →
  Schneider M340 PLC injection demo). Deeply related to CVE-2022-24404 (no
  integrity) and the Class-2/Class-3 authenticity discussion.
- **Threat model:** **Active.** **Severity (MB):** Critical. **Impact:** loss of
  authenticity / partial loss of confidentiality. **Plane:** AIE/signalling
  (standard-level, all users).
- **Mitigation (MB):** for data use, add TLS/VPN over TETRA; otherwise tailor to
  risk.

### MBPH-2025-001 — 2023 AIE fix ineffective (NO CVE)
- **Description (MB):** ETSI's fix for **CVE-2022-24401** that reached firmware is
  **ineffective** at preventing keystream-recovery attacks; radios "remain
  vulnerable". **No CVE granted yet** — temporary placeholder reference.
- **Threat model:** **Active.** **Severity (MB):** Critical. **Plane:** AIE.
- **Mitigation (MB):** await a radio firmware patch and deploy to all radios.
- **Research hook:** Track C RESEARCH_HYPOTHESES **H-7** — examine the V4.2.1
  cl.6 KSG IV construction vs the claimed-ineffective fix (offline, no attack).

---

## E2EE ↔ AIE relationship (as documented)

- E2EE is "an additional layer **on top of** AIE (the TEA suite)".
- E2EE is **not** governed by ETSI; ETSI "merely facilitates" it; protocols are
  **TCCA SFPG** recommendations, implemented per vendor.
- AIE "provides **some** degree of additional protection, although many caveats
  exist"; "there are many ways to defeat the air interface encryption".
- **Therefore:** the 2025 E2EE findings are **not** fixed by AIE, and the 2025
  standard-level findings (52943, 52944, MBPH-2025-001) are **not** fixed by
  E2EE. The two planes fail independently.

## General notes (MB)

- All listed items were "validated in practice" (MB lab / real networks) — this
  is **MB's** validation, recorded as `SOURCE-DOCUMENTED`; **not** Track C
  LAB-VERIFIED.
- "No immediate evidence" of in-the-wild exploitation.
- "The remaining vulnerabilities cannot easily be patched"; PoC not released.

See [`VULNERABILITY_MATRIX.csv`](VULNERABILITY_MATRIX.csv) and
[`MITIGATION_MATRIX.csv`](MITIGATION_MATRIX.csv).
