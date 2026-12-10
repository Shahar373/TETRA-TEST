# TETRA Security Architecture — Independent Model (Track C)

Primary standard: **ETSI TS 100 392-7 V4.2.1 (2026-04)** `[ETSI-SEC]`, with the
air interface in **EN 300 392-2 V3.8.1** `[ETSI-AI]` and direct-mode security in
**EN 300 396-6 V1.6.1** `[ETSI-DMO-SEC]`. Evidence classes per
[`evidence/EVIDENCE_CLASSIFICATION.md`](evidence/EVIDENCE_CLASSIFICATION.md).
Clause numbers were observed directly in the V4.2.1 text.

> **Reading guide.** This is an independent reconstruction for research use, not
> a substitute for the standard. Where a statement is `STANDARDS-DEFINED` it cites
> a clause; where it is our synthesis it is marked `[synthesis]`.

---

## 1. Layers of protection (the two independent planes)

TETRA confidentiality/authenticity is provided by **two independent and
separately-keyed planes**. Conflating them is the single most common error in
TETRA security discussion, so the model keeps them strictly apart:

```
            ┌─────────────────────────────────────────────────────────┐
  E2EE      │  End-to-End Encryption (application/user plane)           │
  plane     │  • NOT specified by ETSI core; "facilitated" only         │
            │  • Governed by TCCA SFPG recommendations + vendor impl    │
            │  • Protects media (voice/SDS) MS-to-MS, through the SwMI   │
            └─────────────────────────────────────────────────────────┘
                              (payload is opaque to the SwMI)
            ┌─────────────────────────────────────────────────────────┐
  AIE       │  Air Interface Encryption (link plane)                    │
  plane     │  • TS 100 392-7 cl.6; KSG = a TEA algorithm               │
            │  • Hop-by-hop: MS ↔ cell. SwMI sees plaintext at the BS   │
            │  • Keyed by ECK (derived from DCK/MGCK/CCK/SCK)           │
            └─────────────────────────────────────────────────────────┘
```

Key consequences `[synthesis]`:

- **AIE terminates at the base station.** The SwMI (and anyone with access to
  it) sees AIE-plaintext. AIE protects the radio link, not end-to-end.
- **E2EE is opaque to the SwMI** and survives across the infrastructure, but is
  **outside the ETSI core standard** — the standard only *facilitates* carrying
  proprietary E2EE (`SOURCE-DOCUMENTED`, `[MB-2T2B]`). Its security therefore
  depends on the *vendor* implementation (e.g. Sepura Embedded E2EE) and the TCCA
  SFPG profile, not on ETSI AIE guarantees.
- The two planes are **separately keyed** and have **separate failure modes**. A
  network can run strong AIE and weak/absent E2EE, or vice versa.

---

## 2. Security classes (the air-interface posture)

`STANDARDS-DEFINED` — TS 100 392-7 V4.2.1, cl. **4.0**, Table 4.1.

| Class | Authentication (cl.4) | OTAR (cl.4) | Encryption (cl.6) | Enable/Disable (cl.5) |
|-------|-----------------------|-------------|-------------------|-----------------------|
| **1** | Optional | Optional (note 3) | — (none) | Optional |
| **2** | Optional | Optional | **Mandatory** (SCK/SCKX) | Optional |
| **3** | **Mandatory** (note 1) | **Mandatory** (note 2) | **Mandatory** (DCK/MGCK) | Optional (†recommended) |

- Note 1: authentication is required for generation of DCK/DCKX.
- Note 2: OTAR for CCK/CCKX is mandatory in class 3; other OTAR is optional.
- A cell supports at any one time: class 1 only; class 2 only; class 2+1;
  class 3 only; or class 3+1. **Class 2 and class 3 are not permitted in the
  same cell** (cl. 4.0).

### 2.1 Class is NOT an algorithm — the critical distinction

The security **class** says *whether* authentication/OTAR/encryption are present
and *which key type* (SCK for class 2, DCK/MGCK for class 3). It does **not** say
*which cipher* performs the encryption, and it says nothing about E2EE:

- The cipher is selected independently as a **KSG number** (cl. 6.3.1), mapping
  to a TEA algorithm (TEA1–TEA4 = "TEA set A"; TEA5–TEA7 = "TEA set B").
- Therefore **"Class 3" does not imply TEA2/TEA3, does not imply strong crypto,
  and does not imply E2EE.** A class-3 network running TEA1 has class-3 *key
  management* over a cipher that is `SOURCE-DOCUMENTED` as effectively broken
  (CVE-2022-24402). (`[ETSI-SEC]` cl.4.0/6.3 + `[MB-AUTHFLAWS]`.)

This independence is enforced throughout Track C and is the basis for the
analysis engine treating `security_class` and `algorithm_id` as orthogonal
fields.

### 2.2 What authentication actually protects (per class)

`SOURCE-DOCUMENTED` `[MB-AUTHFLAWS]`, consistent with `[ETSI-SEC]` cl.4.1:

- In **non-class-3** cells, authentication only governs *registration* on the
  network; it plays **no role** in protecting the authenticity/integrity of
  ordinary traffic or signalling.
- **Class 3** binds authentication to traffic/signalling encryption through the
  key-derivation procedure (DCK from the authentication exchange). But — see
  CVE-2022-24404 — AIE provides **no ciphertext integrity**, so an attacker who
  can defeat/bypass the cipher can still inject, regardless of authentication.

---

## 3. Authentication (TAA1 set)

`STANDARDS-DEFINED` — cl. 4.1. Symmetric secret-key mutual authentication.

- The shared secret is the **authentication key K**, known only to the
  **Authentication Centre (AuC)** inside the SwMI and to the MS (representing the
  **ITSI**). K **never leaves the AuC** (cl. 4.1.1).
- The AuC issues a **Session authentication Key KS** (and KS′) to the entity
  (e.g. BS) that runs the protocol, so K itself is never exposed in the SwMI.
- Random challenges **RAND1** (infra→MS) and **RAND2** (MS→infra), with responses
  **RES/XRES**, prove knowledge of the shared secret. The TAA1 family algorithms
  (TA11/TA12 produce KS/KS′ and the challenge responses; see
  [`CRYPTOGRAPHIC_ALGORITHMS.md`](CRYPTOGRAPHIC_ALGORITHMS.md)) drive this.
- **Mutual, MS-only, and infra-only (unilateral)** variants exist (cl. 4.1.2–4.1.4).

```mermaid
sequenceDiagram
    participant MS
    participant BS as BS / SwMI
    participant AuC as Auth Centre (holds K)
    AuC->>BS: KS, KS' (derived from K)   %% K never leaves AuC
    BS->>MS: RAND1 (+ RS)
    MS->>BS: RES1, RAND2
    BS->>MS: RES2, R1 result
    Note over MS,BS: DCK1 from MS-auth, DCK2 from infra-auth
    Note over MS,BS: DCK = TB4(DCK1, DCK2)   (unilateral ⇒ one part = 0)
```

**Security note (CVE-2022-24400 context):** in *unilateral* authentication the
standard itself sets the unused DCK half to zero (DCK2=0 for MS-by-infra;
DCK1=0 for infra-by-MS, cl. 4.2.1.2). The published flaw is that a MITM able to
**predict RAND2** can drive the derivation so the resulting **DCK = 0**
(`SOURCE-DOCUMENTED` `[NVD-24400]`, `[MB-BURST]`). This is a key-pinning /
uplink-interception issue, not a full MITM (`[MB-BURST]`).

---

## 4. Key architecture (summary; detail in KEY_LIFECYCLE.md)

`STANDARDS-DEFINED` — cl. 4.2. Each key may have a **TEA-set-B "extended"**
variant (suffix **X**), added for TEA5–7 support.

| Key | Clause | Plane/role | Class |
|-----|--------|-----------|-------|
| **K** | 4.1.5 | Long-term authentication secret (AuC↔MS) | all (auth) |
| **KS / KS′** | 4.1 | Session authentication keys (derived from K) | 3 |
| **DCK / DCKX** | 4.2.1 | Derived Cipher Key from auth (TB4 / TA14) | 3 |
| **GCK / GCKX** | 4.2.2 | Group Cipher Key (never used directly) | 3 |
| **MGCK / MGCKX** | 4.2.2 | Modified GCK = GCK⊕CCK via TA71/TA72 (used on air) | 3 |
| **CCK / CCKX** | 4.2.3 | Common Cipher Key (per LA) | 3 |
| **SCK / SCKX** | 4.2.4 | Static Cipher Key (set of ≤32, SCKN/SCK-VN) | 2 (+class-3 fallback) |
| **GSKO / GSKOX** | 4.2.5 | Group Session Key for OTAR (seals group keys) | 3 |
| **KSO / KSOX** | 4.2.4/4.5 | Session Key for OTAR (seals individual keys) | 2/3 |
| **ECK** | 4.2.7 / 3.1 | **Encryption Cipher Key** — actual input to the KSG | 2/3 |
| **ESI** | 4.2.6 | Encrypted Short Identity (from CCK or SCK) | 2/3 |

The **ECK** is the single key the air-interface KSG consumes. It is derived from
the class-appropriate key (DCK/MGCK in class 3, SCK in class 2). The KSG's
initialization vector mixes in **CN (carrier number), CC (colour code), LA-id**
and time/frame numbering (cl. 6) — the IV is publicly determined, which is the
structural root of CVE-2022-24401 (see §6).

---

## 5. Entity / infrastructure model `[synthesis]`

```mermaid
flowchart LR
    subgraph MSplane[Mobile domain]
      MS1[MS / ITSI]
      MS2[MS / ITSI]
    end
    subgraph SwMI[SwMI - Switching & Management Infrastructure]
      BS1[Base Station / cell\nAIE terminates here]
      BS2[Base Station / cell]
      AuC[(Authentication Centre\nholds K)]
      KMF[(Key Mgmt Facility / OTAR\nSCK,CCK,GCK,GSKO)]
      MSC[Switch / MSC + ISI to other SwMI]
    end
    MS1 <-->|AIE link: ECK| BS1
    MS2 <-->|AIE link: ECK| BS2
    BS1 --- MSC
    BS2 --- MSC
    AuC -. KS/KS' .- BS1
    KMF -. OTAR sealed keys .- BS1
    MSC <-->|ISI: AI key transfer cl.4.5.16| MSC
    MS1 -. E2EE payload opaque to SwMI .- MS2
```

- **MS** — mobile station, identified by ITSI (and SSI/GSSI on air, obfuscated by
  ESI). Holds K, current DCK/DCKX, SCK set, GCK/MGCK, E2EE keys.
- **Base Station / cell** — runs the AIE; **sees AIE-plaintext**. Holds ECK for
  active links.
- **AuC** — sole holder of K; issues KS/KS′.
- **Key Management Facility / OTAR** — provisions & rotates SCK/CCK/GCK/GSKO.
- **MSC / ISI** — switching; the Inter-System Interface transfers AI cipher keys
  between SwMIs (cl. 4.5.16) for migration.
- **E2EE endpoints** — the two MSs; the SwMI relays E2EE media without the key.

---

## 6. Structural weaknesses visible at the architecture level

These are architecture-level observations that the vulnerability KB develops in
detail. All are `SOURCE-DOCUMENTED` unless marked.

1. **Public, unauthenticated IV/time → keystream control (CVE-2022-24401).** The
   KSG IV is built from broadcast parameters (frame counters / network time, CN,
   CC, LA-id, cl. 6). An active adversary manipulating these forces keystream
   reuse → decryption oracle. ETSI's 2023 fix is reported ineffective
   (MBPH-2025-001).
2. **No AIE ciphertext integrity (CVE-2022-24404).** Stream-cipher XOR with no
   MAC → bit-flip malleability and injection on all non-E2EE traffic, regardless
   of TEA cipher.
3. **Algorithm strength is independent of class (CVE-2022-24402).** TEA1 reduces
   an 80-bit key to 32 effective bits; a class-3 TEA1 network is strong in key
   *management* but weak in *confidentiality*.
4. **One network key shared across AIE algorithms (CVE-2025-52943).** In
   multi-cipher networks the SCK/CCK is identical across supported algorithms, so
   a key recovered via the weakest (TEA1) decrypts the others.
5. **Identity obfuscation is reversible (CVE-2022-24403).** ESI via TA61 uses a
   64-bit value derived from SCK; a few known identity pairs reverse it →
   deanonymization/tracking.
6. **E2EE is a separate, vendor plane (2025 findings).** E2EE voice replay
   (CVE-2025-52940), weakened E2EE key (CVE-2025-52941, 128→56 bits), SDS replay
   (CVE-2025-52942) are implementation findings on Sepura Embedded E2EE and **may
   or may not** apply to other E2EE solutions (`[MB-2T2B]`).

See [`MIDNIGHT_BLUE_2023.md`](MIDNIGHT_BLUE_2023.md) and
[`MIDNIGHT_BLUE_2025.md`](MIDNIGHT_BLUE_2025.md).

---

## 7. What this architecture means for passive observation

A passive observer at the air interface sees ESI-obfuscated identities, the
security-class posture (broadcast), the KSG number in use, OTAR *transactions*
(sealed key material) and key *version* metadata — but **not** the underlying
secret keys, and not AIE-plaintext without the keys. This is formalized in
[`PASSIVE_OBSERVABILITY_MATRIX.md`](PASSIVE_OBSERVABILITY_MATRIX.md) and drives
what the analysis engine is allowed to assert.
