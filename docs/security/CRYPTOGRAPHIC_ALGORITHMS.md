# TETRA Cryptographic Algorithms (Track C)

Covers the **TEA** (TETRA Encryption Algorithm) air-interface cipher suite and
the **TAA1/TAA2** authentication & key-management function families. Evidence
classes tagged throughout.

> **Specification availability.** The TEA ciphers and the TAA1 TA-functions are
> specified in **ETSI TS 101 053 Parts 1–7** `[ETSI-TEA]`, historically
> restricted/NDA. Track C has **not read** that series; algorithm *internals*
> below are `UNKNOWN` to us except where a public source documents a specific
> property. We do **not** reproduce these primitives (RESEARCH_BOUNDARIES §4).

---

## 1. TEA cipher suite (Air Interface Encryption)

`STANDARDS-DEFINED` (set membership, TS 100 392-7 V4.2.1 cl.2 names
"Part 1: TEA1" … "Part 7: TEA7") + `SOURCE-DOCUMENTED` for intended markets and
weaknesses.

| Algo | Set | Nominal key | Effective strength | Public spec? | Intended use (as documented) | Known weakness | Evidence |
|------|-----|-------------|--------------------|--------------|------------------------------|----------------|----------|
| **TEA1** | A | 80-bit | **32-bit** (key register init compresses 80→32) | TS 101 053-1 (restricted) | Commercial / restricted-export | **Backdoor/export reduction** → brute-forceable in minutes | `SOURCE-DOCUMENTED` `[NVD-24402]`,`[MB-BURST]` |
| **TEA2** | A | 80-bit | No public reduction reported | TS 101 053-2 (restricted) | European public-safety (restricted) | None publicly reported; not independently assessed here | `UNKNOWN` internals |
| **TEA3** | A | 80-bit | No *key-size* reduction reported | TS 101 053-3 (restricted) | Extra-European public-safety (where TEA2 unavailable) | None of the TEA1 type reported; see note | `UNKNOWN` internals |
| **TEA4** | A | 80-bit | **Reduced** (blog: "intentionally weakened") | TS 101 053-4 (restricted) | Commercial / restricted-export | Blog claims intentional weakening | `SOURCE-DOCUMENTED` `[MB-AUTHFLAWS]` (blog only) |
| **TEA5** | B | (set B) | Not publicly characterized | TS 101 053-5 (restricted) | Set B successor track (std. 2022) | None reported | `UNKNOWN` |
| **TEA6** | B | (set B) | Not publicly characterized | TS 101 053-6 (restricted) | Set B successor track | None reported | `UNKNOWN` |
| **TEA7** | B | (set B) | **Reduced** (blog: "intentionally weakened") | TS 101 053-7 (restricted) | Set B successor track | Blog claims intentional weakening | `SOURCE-DOCUMENTED` `[MB-AUTHFLAWS]` (blog only) |

### Notes & caveats (anti-overclaim)

- **TEA1 effective strength = 32 bits.** The precise figure "80→32 bits" is the
  **NVD/CVE wording** (`[NVD-24402]`: *"compresses the 80-bit key to only 32 bits
  for usage during the keystream generation phase"*). The Midnight Blue research
  page itself does **not** print a bit number (it says "trivially brute-forceable
  ... in minutes"). Track C cites the **CVE** for the 32-bit figure.
- **TEA4 / TEA7 "intentionally weakened"** appears **only in the Midnight Blue
  blog** `[MB-AUTHFLAWS]`, not on the main TETRA:BURST page and not in a CVE we
  read. Treated as a **single-source** claim; **not** independently verified.
  No effective-bit figure is available → `UNKNOWN` magnitude.
- **TEA2 / TEA3 / TEA5 / TEA6**: no public key-reduction claim found. **Absence
  of a reported weakness is not evidence of strength.** Internals `UNKNOWN`.
- `[MB-BURST]` guidance: for confidentiality purposes, treat **TEA1** (and per
  the blog, TEA4/TEA7) as **equivalent to cleartext**. This is the researchers'
  operational advice, `SOURCE-DOCUMENTED`.
- **KSG usage.** The TEA cipher acts as the Key Stream Generator (cl.6.3): it is
  a **stream cipher**; ciphertext = plaintext ⊕ keystream. The IV is built from
  public parameters (time, CN, CC, LA-id). Stream-cipher + public-IV + no-MAC is
  the structural basis of CVE-2022-24401 (keystream reuse) and CVE-2022-24404
  (malleability) — these are **cipher-agnostic** (affect any TEA).

### Set A vs Set B

- **Set A = TEA1–TEA4** (2016-era, in EN 300 392-2 V3.8.1 world). Uses base keys
  (SCK/CCK/GCK/DCK).
- **Set B = TEA5–TEA7**, "standardized 2022" (`SOURCE-DOCUMENTED`, Wikipedia
  pointer + V4.2.1 structure). Uses **extended "X" keys** (SCKX/CCKX/GCKX/DCKX)
  and the MAE message-authentication mechanism (V4.2.1 cl.6.7.1.2a). Set B is the
  standards-track direction for stronger/unbackdoored AIE, but **TEA7 is reported
  weakened** by the blog — so "set B" ≠ "all strong".

---

## 2. TAA1 authentication & key-management functions

`STANDARDS-DEFINED` — the TA-function identifiers below were observed in
TS 100 392-7 V4.2.1. Their *internals* are in `[ETSI-TEA]` (restricted) and are
`UNKNOWN` to Track C. Roles are inferred from how the Security spec invokes them.

| Function(s) | Role (as used in TS 100 392-7 V4.2.1) | Clause context |
|-------------|----------------------------------------|----------------|
| **TA11, TA21** | Session authentication key derivation (KS/KS′ from K) `[synthesis]` | cl.4.1 authentication |
| **TA12, TA22** | Challenge/response computation (RES/XRES) `[synthesis]` | cl.4.1 |
| **TA13, TA23** | DCK component derivation (DCK1/DCK2) `[synthesis]` | cl.4.2.1 |
| **TA14** | **DCKX** derivation from KS,KS′,RAND1,RAND2 | cl.4.2.1.3 |
| **TA15** | Set-B authentication support `[synthesis]` | cl.4.1 |
| **TB4** | Combine DCK1,DCK2 → **DCK** | cl.4.2.1.2, Fig.4.7 |
| **TB5 / TB2 / TB3 / TB7** | Key-combination/derivation building blocks `[synthesis]` | cl.4.2/6 |
| **TA31–TA34** | SCK / fallback key handling `[synthesis]` | cl.4.2.4 |
| **TA41, TA42** | CCK derivation/handling `[synthesis]` | cl.4.2.3 |
| **TA51, TA52** | **SCK sealing / unsealing** for OTAR (TA51 seal, TA52 unseal) | cl.4.2.4.0c |
| **TA53, TA54** | **SCKX sealing / unsealing** for OTAR | cl.4.2.4.0d/e |
| **TA61** | **ESI (identity) encryption** — uses 64-bit value derived from SCK/CCK | cl.4.2.6; **CVE-2022-24403** |
| **TA71, TA72** | **MGCK = modify GCK by CCK** (TA71) / MGCKX (TA72) | cl.4.2.2 |
| **TA81–TA84** | GCK/GCKX sealing & handling `[synthesis]` | cl.4.2.2/4.5.3 |
| **TA91–TA94** | GSKO/GSKOX handling `[synthesis]` | cl.4.2.5/4.5.13 |
| **TA101–TA106** | Extended (set-B) key-management (e.g. **TA104**: KSOX/EGSKO from K2/GSKOX) | cl.4.2.4/4.5 |

- **TA61 is the identity-protection function** behind CVE-2022-24403: NVD wording
  is *"The TETRA TA61 identity encryption function internally uses a 64-bit value
  derived exclusively from the SCK"* and three known identity pairs recover it.
  This matches cl.4.2.6 (ESI generated from SCK/CCK). `SOURCE-DOCUMENTED`
  `[NVD-24403]`.
- **TB4** is the DCK combiner; it is the function manipulated in the CVE-2022-24400
  DCK-to-zero scenario (unilateral-auth zeroing + predicted RAND2).

### TAA2
`[MB-BURST]` lists **"Migrate to TAA2 (long-term)"** as the mitigation for
CVE-2022-24403. TAA2 is thus a **newer authentication/identity-protection
function set** intended to replace the weak TA61 identity scheme.
Track C has **no primary specification** for TAA2 (`UNKNOWN` internals;
existence and purpose `SOURCE-DOCUMENTED` via the mitigation column).

---

## 3. E2EE algorithms (vendor / TCCA plane)

Not ETSI-core. `SOURCE-DOCUMENTED` `[MB-2T2B]`:

- E2EE is "an additional layer on top of AIE"; ETSI "merely facilitates"
  integration; the protocols are defined by **TCCA SFPG recommendations** and
  implemented per vendor (e.g. **Sepura Embedded E2EE**).
- **E2EE algorithm ID 135** = an **intentionally weakened AES-128** whose traffic
  keys provide **56-bit effective** security (keys are 128-bit on the wire).
  → CVE-2025-52941.
- Track C models this as the **property** "AES-128 with 72 key bits fixed →
  56 effective bits" using a *real validated AES-128* plus a reduction wrapper
  (see [`../../src/security`](../../src/security) and
  [`MIDNIGHT_BLUE_2025.md`](MIDNIGHT_BLUE_2025.md)). This models the *weakness
  class*; it does not reproduce Sepura's implementation.

---

## 4. What Track C validates vs what it documents

| Primitive | In-repo status |
|-----------|----------------|
| **AES-128** | **SOFTWARE-VERIFIED** — implemented in C, validated against the FIPS-197 C.1 known-answer vector. Basis for the E2EE 56-bit *property* model. |
| **TEA1–TEA7** | **UNSUPPORTED / PENDING** — generic KSG interface only; no reproduction. KATs runnable only if a lab lawfully supplies a reference impl + vectors. |
| **TAA1 TA-functions** | **UNSUPPORTED / PENDING** — documented, not implemented. |
| **Key-reduction weakness class** | **SOFTWARE-VERIFIED** (toy) — demonstrates "N-bit nominal → M<N effective ⇒ 2^M search" generically (models CVE-2022-24402 80→32 and CVE-2025-52941 128→56 as a *property*). |
| **Keystream-reuse / malleability / replay classes** | **SOFTWARE-VERIFIED** (toy) — standard cryptographic facts demonstrated on toy keystreams (models CVE-2022-24401 / -24404 / 2025 replay as *properties*). |

The harness **refuses to emit results for UNSUPPORTED primitives** rather than
fabricate them.
