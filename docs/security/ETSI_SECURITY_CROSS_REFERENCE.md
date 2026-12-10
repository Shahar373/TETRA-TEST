# ETSI Security Cross-Reference (Track C)

A clause-level map of the normative TETRA security standards, so every Track C
claim can point at a specific clause. Clause numbers were observed directly in
the document bodies named below.

| Doc | ID | Version read | Role |
|-----|----|-------------|----- |
| TS 100 392-7 | `[ETSI-SEC]` | **V4.2.1 (2026-04)** | V+D Security — classes, authentication, key mgmt, OTAR, AIE |
| EN 300 392-2 | `[ETSI-AI]` | V3.8.1 (2016-08) | Air Interface — MAC/MLE, where encryption applies on PDUs |
| EN 300 396-6 | `[ETSI-DMO-SEC]` | V1.6.1 (2016-11) | Direct Mode (DMO) security — SCK-based, no infrastructure |
| TS 101 053-1..-7 | `[ETSI-TEA]` | **not read** | Rules for TEA1..TEA7 (restricted). Named in `[ETSI-SEC]` cl.2. |

---

## 1. TS 100 392-7 V4.2.1 — clause map (as observed)

### Clause 4 — Air Interface authentication and key management
| Clause | Title | Track C use |
|--------|-------|-------------|
| 4.0 | Security classes (Table 4.1) | Class model; class≠algorithm. See SECURITY_ARCHITECTURE §2. |
| 4.1.1 | Authentication overview (symmetric, K in AuC, KS session key) | Auth model. |
| 4.1.2 | Authentication of an MS | TAA1 MS-auth; RAND1/RES1. |
| 4.1.3 | Authentication of the infrastructure | Infra-auth; RAND2/RES2. |
| 4.1.4 | Mutual authentication | Both DCK1,DCK2 generated. |
| 4.1.5 | The authentication key (K) | K never leaves AuC. |
| 4.1.6 | Equipment authentication | TEI-based; distinct from ITSI auth. |
| 4.1.7–4.1.9 | Authentication when migrated | ISI / visited-SwMI auth. |
| 4.2.1 | Derived Cipher Key (DCK/DCKX) | DCK=TB4(DCK1,DCK2); DCKX=TA14(KS,KS′,RAND1,RAND2). CVE-2022-24400. |
| 4.2.2 | Group Cipher Key (GCK/GCKX) | MGCK=TA71(GCK,CCK); GCKN, GCK-VN. |
| 4.2.3 | Common Cipher Key (CCK/CCKX) | Per-LA; OTAR mandatory in class 3. |
| 4.2.4 | Static Cipher Key (SCK/SCKX) | ≤32 per ITSI; SCKN/SCK-VN; TA51/52 sealing; SCKN 31/32 class-3 fallback. |
| 4.2.5 | Group Session Key for OTAR (GSKO/GSKOX) | Seals group key distribution. |
| 4.2.6 | Encrypted Short Identity (ESI) | From CCK (class 3) or SCK (class 2). CVE-2022-24403 (TA61). |
| 4.2.7 | Encryption Cipher Key (ECK) | The key actually input to the KSG. |
| 4.2.8 | Summary of AI key management | Cross-check of key→algorithm→class. |
| 4.3.x | Primitives (auth, SCK/GCK/GSKO transfer) | Service primitives for engine event taxonomy. |
| 4.4.1 | Authentication state transitions | Basis for the auth state-machine model (Phase C5). |
| 4.4.2 | Authentication protocol sequences | PDU-level auth flow. |
| 4.5.1 | CCK delivery — protocol functions | OTAR; mandatory class 3. |
| 4.5.2 | OTAR — Static Cipher Key | SCK OTAR. |
| 4.5.3 | OTAR — Group Cipher Key | GCK OTAR. |
| 4.5.4 | Cipher key association to group address | GCKN↔GSSI. |
| 4.5.5 | Notification of key change (D-CK CHANGE DEMAND) | Key-version metadata on air (GCK-VN etc.). |
| 4.5.6 | Security class change | Class-transition events. |
| 4.5.7 | Notification of key in use | Observable key-id metadata. |
| 4.5.8 | GCK/GCKX activation/deactivation | Key-activation events. |
| 4.5.9 | Deletion of SCK/GCK/GSKO | Key-expiry/deletion events. |
| 4.5.10 | AI Key Status Enquiry | Observable key-status transaction. |
| 4.5.12 | OTAR retry mechanism | Failure handling. |
| 4.5.13 | OTAR — Group Session Key for OTAR | GSKO OTAR. |
| 4.5.14 | OTAR interaction and queuing | Ordering/robustness. |
| 4.5.15 | Session Key for OTAR in visited SwMI | Migration OTAR. |
| 4.5.16 | Transfer of AI cipher keys across the ISI | Cross-SwMI key transfer. |

### Clause 5 — Enable/disable
| 5.0–5.4 | Enable/disable (permanent/temporary), with/without authentication | Device kill/stun; 5.4.4/5.4.5 "without authentication" are abuse-relevant. |

### Clause 6 — Air Interface encryption
| 6.1 | General principles | AIE scope. |
| 6.2 | Security class (notification; LA constraints) | 6.2.0 class notification is broadcast (observable). |
| 6.3 | Key Stream Generator (KSG) | 6.3.1 **KSG numbering and selection** — the algorithm is chosen by number, independent of class. |
| 6.4 | Encryption mechanism | Keystream XOR; **IV mixes CN, CC, LA-id + frame/time** → CVE-2022-24401 root. |
| 6.7.1.2a | MAE mechanism (SCKX) | TEA-set-B message-authentication extension (observed in V4.2.1). |

### Annexes (informative/normative, as listed)
- Annex D (informative): *Transition between air interface encryption algorithms
  in TEA set A* — relevant to multi-cipher migration (CVE-2025-52943).

---

## 2. Revision comparison — V4.1.1 (2022-10) → V4.2.1 (2026-04)

**Method & honesty note.** We read the **V4.2.1** body in full; **V4.1.1** was
seen only as an ETSI directory listing (folder dated 2022-10-31), **body not
parsed**. A precise clause-by-clause diff is therefore **`PENDING`** (needs the
V4.1.1 body). The following are *observations about V4.2.1* plus *inferences*
clearly marked.

Observed in V4.2.1 (`STANDARDS-DEFINED`):

- A fully developed **"TEA set B"** (TEA5–TEA7) track running in parallel to
  "TEA set A" (TEA1–TEA4), with **extended "X" key variants** throughout:
  DCKX, CCKX, GCKX, GSKOX, SCKX, KSOX, and MGCKX.
- An **MAE mechanism** (message authentication extension) tied to SCKX
  (cl. 6.7.1.2a) — i.e. an air-interface message-authentication capability for
  the TEA-set-B track.
- OTAR algorithms extended for the X-keys (e.g. **TA104** deriving KSOX/EGSKO
  from the extended session keys; TA53/TA54 for SCKX sealing alongside TA51/TA52
  for SCK).

Inference (`HYPOTHETICAL`, to be confirmed against the V4.1.1 body):

- TEA set B and several X-key mechanisms are plausibly the standards-track
  response to the 2023 TETRA:BURST disclosures (new, non-export-weakened
  ciphers + an air-interface message-authentication option to address the
  "no ciphertext integrity" class of issue, CVE-2022-24404). **Whether these
  first appeared in V4.1.1 or V4.2.1 is `UNKNOWN`** until both bodies are
  diffed — TEA set B was publicly noted as "standardized in 2022", so some of
  this may already be in V4.1.1.
- `[MB-2T2B]` states ETSI's AIE fix (for CVE-2022-24401) that reached firmware
  is **ineffective** (MBPH-2025-001). This is a statement about the *fix*, not
  about which revision carries it; cross-check against the V4.2.1 cl.6 KSG IV
  construction is a Phase C5 task (see RESEARCH_HYPOTHESES H-7).

### Newer revisions?
V4.2.1 (2026-04-02) is the **highest version present in the ETSI deliver tree**
as of 2026-12-09. No newer revision was observed. (`STANDARDS-DEFINED` via the
directory listing.)

---

## 3. EN 300 392-2 (Air Interface) & EN 300 396-6 (DMO security)

- `[ETSI-AI]` **V3.8.1 (2016-08)** — defines the MAC/MLE and the PDUs
  (e.g. **MAC RESOURCE**) whose *encryption mode element* carries the SCK-VN bit
  and KSG selection referenced by `[ETSI-SEC]` cl. 4.2.4/6. Used by Track C to
  anchor *where on the air* the security metadata the engine consumes appears.
  (Body read; detailed PDU clause extraction is a follow-up task.)
- `[ETSI-DMO-SEC]` **V1.6.1 (2016-11)** — DMO is **SCK-based** (no SwMI, no DCK,
  no OTAR infrastructure); security classes map differently. DMO is important
  because the 2025 E2EE and injection findings also discuss direct-mode-style
  threat models. (Body read; dedicated DMO section is a follow-up.)

> Both EN documents are from 2016 and predate TEA set B / the X-keys. The Air
> Interface and DMO security framing is therefore the **set-A** world; the
> TEA-set-B additions live in TS 100 392-7 V4.2.1. This version skew is itself a
> research note (interoperability / backward-compat — RESEARCH_HYPOTHESES H-8).

---

## 4. Ambiguities & implementation-dependent behaviour (for the engine)

Items the standard leaves to the implementation/policy — the engine must treat
the resulting on-air state as **observed fact**, never infer the policy:

- **SCK-VN replay-validity** — "The method of determining a valid SCK-VN ... is
  outside the scope of the present document" (cl. 4.2.4.0b). ⇒ replay protection
  for SCK OTAR is implementation-defined. Engine: flag, do not assume.
- **GCK/GCKX usage** — "determined by the security policy of the serving SwMI"
  (cl. 4.2.2). ⇒ group-key posture is policy, not standard.
- **Re-authentication on roaming** — frequency is implementation-dependent;
  `[MB-AUTHFLAWS]` reports many BSs skip it (enabling impersonation). Engine:
  observe auth events, do not assume re-auth occurred.
- **Concurrent classes in a SwMI** — permitted by signalling even though a cell
  is single-class (cl. 4.0); class transitions (cl. 4.5.6) are observable events.
