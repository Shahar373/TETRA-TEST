# Track C — Research Source Registry

Every source Track C relies on, with its **verification status** as of the date
shown. "Read" means the body was actually retrieved and parsed by this project;
"Listing only" / "Not read" / "404" are recorded honestly so downstream claims
can be classed correctly (see
[`docs/security/evidence/EVIDENCE_CLASSIFICATION.md`](../docs/security/evidence/EVIDENCE_CLASSIFICATION.md)).

Last verification sweep: **2026-12-09.**

Sources are referenced elsewhere by their `[ID]`.

---

## A. ETSI standards

| ID | Document | Version read | Status | Notes |
|----|----------|--------------|--------|-------|
| `[ETSI-SEC]` | ETSI TS 100 392-7 — TETRA V+D Part 7: **Security** | **V4.2.1 (2026-04)** | **Read (full text)** | Current latest in ETSI deliver tree (folder dated 2026-04-02). Primary source for classes, keys, OTAR, authentication. |
| `[ETSI-SEC-V411]` | ETSI TS 100 392-7 — Security | V4.1.1 (2022-10) | Listing only | Prior revision; used for revision comparison (folder date 2022-10-31). Body not separately parsed. |
| `[ETSI-AI]` | ETSI EN 300 392-2 — TETRA V+D Part 2: **Air Interface** | **V3.8.1 (2016-08)** | **Read (full text)** | Latest listed version. |
| `[ETSI-DMO-SEC]` | ETSI EN 300 396-6 — TETRA **DMO** Part 6: Security | **V1.6.1 (2016-11)** | **Read (full text)** | Latest listed version. |
| `[ETSI-TEA]` | ETSI TS 101 053 Parts 1–7 — Rules for TEA1…TEA7 | — | **Not read** | Restricted distribution. Named as normative reference inside `[ETSI-SEC]` (cl. 2, "Part 1: TEA1" … "Part 7: TEA7"). Content UNKNOWN to us. |

ETSI deliver tree (directory listings read):
- `https://www.etsi.org/deliver/etsi_ts/100300_100399/10039207/`
- `https://www.etsi.org/deliver/etsi_en/300300_300399/30039202/`
- `https://www.etsi.org/deliver/etsi_en/300300_300399/30039606/`

> ETSI deliverables are publicly downloadable. Clause numbers cited in Track C
> docs were observed directly in the V4.2.1 / V3.8.1 / V1.6.1 text. We do not
> reproduce substantial verbatim passages of ETSI text in this repository.

## B. Midnight Blue research (primary vulnerability source)

| ID | Page | Status | Notes |
|----|------|--------|-------|
| `[MB-BURST]` | TETRA:BURST (2023) — `midnightblue.nl/research/tetraburst` | **Read** | 5 CVEs (2022-24400…24404). Severity labels, mitigation table, FAQ. |
| `[MB-2T2B]` | 2TETRA:2BURST (2025) — `midnightblue.nl/research/2tetra2burst` | **Read** | 2025 CVEs + MBPH-2025-001; E2EE / Sepura focus. Page dated Aug 2025. |
| `[MB-RETETRA]` | RE:TETRA — `midnightblue.nl/research/retetra` | **Read** | Device/embedded CVEs (TI OMAP-L138, Motorola). |
| `[MB-AUTHFLAWS]` | Blog: TETRA authentication flaws — `midnightblue.nl/blog/tetra-authentication-flaws` | **Read** | Class 2 vs Class 3 authenticity discussion; CVE-2025-52944 context; TEA set B note. |
| `[MB-SEPURA]` | Blog: Sepura device vulnerabilities | **Not read** | Linked; left for a later sweep. Content UNKNOWN. |
| `[MB-CRYPTO]` | `github.com/MidnightBlueLabs/TETRA_crypto` | **Not read / not vendored** | Reference impl of TETRA primitives. Out of scope to reproduce (see RESEARCH_BOUNDARIES §4). |
| `[MB-ETEE]` | `github.com/MidnightBlueLabs/TETRA_etee` | **Not read** | 2025 E2EE research code. |

## C. CVE authorities

Verified via the **NVD JSON API** (`services.nvd.nist.gov/rest/json/cves/2.0`)
and cve.org, 2026-12-09.

| ID | Status | Notes |
|----|--------|-------|
| `[NVD-24400]` CVE-2022-24400 | **Read (NVD)** | CNA cert@ncsc.nl. NIST 5.9 MEDIUM; CERT-NL 7.5 HIGH. DCK-to-zero / MITM predicting RAND2. |
| `[NVD-24401]` CVE-2022-24401 | **Read (NVD)** | NIST 8.1 HIGH. Keystream re-use via unauthenticated TDMA frame counters / network time. |
| `[NVD-24402]` CVE-2022-24402 | **Read (NVD)** | NIST 7.5 HIGH. TEA1 key register init "compresses the 80-bit key to only 32 bits". TEA1 only. |
| `[NVD-24403]` CVE-2022-24403 | **Read (NVD)** | NIST 4.3 MEDIUM. TA61 identity function uses 64-bit value derived from SCK; 3 known identity pairs suffice. |
| `[NVD-24404]` CVE-2022-24404 | **Read (NVD)** | NIST 7.5 HIGH. "Lack of cryptographic integrity check" → bit-by-bit malleability. |
| `[CVE-2025-52940]` | **NOT in NVD (0 results 2026-12-09)** | Content only from `[MB-2T2B]`. SOURCE-DOCUMENTED, ID binding unconfirmed by a CVE authority. |
| `[CVE-2025-52941]` | **NOT in NVD** | E2EE algorithm ID 135 = weakened AES-128 → 56-bit effective. Content from `[MB-2T2B]`. |
| `[CVE-2025-52942]` | **NOT in NVD** | E2EE SDS replay. Content from `[MB-2T2B]`. |
| `[CVE-2025-52943]` | **NOT in NVD** | Multi-cipher key reuse across AIE algorithms. Content from `[MB-2T2B]`. |
| `[CVE-2025-52944]` | **NOT in NVD** | Lack of message authentication / injection. Content from `[MB-2T2B]` + `[MB-AUTHFLAWS]`. |
| `[MBPH-2025-001]` | **No CVE assigned** | Vendor placeholder. 2023 AIE (CVE-2022-24401) fix ineffective. From `[MB-2T2B]`. |

RE:TETRA device CVEs (from `[MB-RETETRA]`, not independently re-pulled from NVD):
CVE-2022-25332/25333/25334 (TI OMAP-L138), CVE-2022-26941/26942/26943/27813
(Motorola MTM5000), CVE-2023-23770…23774 (Motorola EBTS/MBTS). Catalogued
separately in the vendor section of the vuln KB; NVD scores for these are
**UNKNOWN** to this sweep.

## D. National CSIRT / advisories

| ID | Status | Notes |
|----|--------|-------|
| `[NCSC-NL]` | advisories.ncsc.nl | **Index read; specific advisory NOT located** | NCSC-NL coordinated both disclosures (stated by `[MB-BURST]`). Specific advisory reference UNKNOWN from this sweep. |

## E. Conference / academic venues (as stated by the primary sources)

Recorded as **SOURCE-DOCUMENTED claims of the Midnight Blue pages**, not
independently attended/read:

- USENIX Security 2023 — "All cops are broadcasting: TETRA under scrutiny"
  (slug names *meijer*). Paper PDF named, **not read** here.
- Black Hat USA 2023 — "All cops are broadcasting: breaking TETRA after decades
  in the shadows" (2023-08-09).
- DEF CON 31 (2023-08-13); CCC 37C3 (2023-12-27) / 38C3 (2024-12-29, TEA set B).
- Black Hat USA 2025 — "2 Cops 2 Broadcasting: TETRA End-To-End Under Scrutiny"
  (2025-08-07); WHY2025 (2025-08-11). 2TETRA:2BURST whitepaper/slides **not read**.

## F. Secondary pointers (used only as pointers, never as primary authority)

- Wikipedia "TETRA" — used only to locate standard/algorithm *names* (TEA Set A
  = TEA1–4, TEA Set B = TEA5–7; TS 101 053 reference). Not cited for any
  security conclusion.

---

## Open source-collection tasks

- [ ] Read `[MB-SEPURA]` and fold device-specific E2EE findings into the vendor KB.
- [ ] Locate the specific NCSC-NL advisory IDs for 2023 and 2025.
- [ ] Re-check NVD for CVE-2025-52940…52944 periodically; upgrade from
      SOURCE-DOCUMENTED to NVD-confirmed when they publish.
- [ ] Obtain the USENIX 2023 paper and 2025 whitepaper for primary-source depth.
- [ ] (Lab, lawful) obtain `[ETSI-TEA]` TS 101 053 series for algorithm detail.
