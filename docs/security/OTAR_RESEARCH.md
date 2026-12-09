# OTAR (Over-The-Air Rekeying) Research (Track C)

Source: TS 100 392-7 V4.2.1 `[ETSI-SEC]`, cl. 4.5 (and 4.2 for the keys).
Evidence classes as tagged. OTAR is the mechanism by which the SwMI distributes
and rotates cipher keys to MSs over the air **in sealed (encrypted) form**.

> **Central discipline.** OTAR carries key material **sealed** under a
> key-encryption key (KSO/KSOX for individuals, GSKO/GSKOX/EGSKO for groups).
> A passive observer sees OTAR *transactions* and *sealed* key material. That is
> **not** recovery of the underlying secret key. "I saw an OTAR PDU" ⇒ metadata
> + ciphertext, never plaintext key.

---

## 1. OTAR protocol functions (cl. 4.5)

| Clause | Function | Key(s) | Class | Observable metadata |
|--------|----------|--------|-------|---------------------|
| 4.5.1 | CCK delivery | CCK/CCKX | 3 (mandatory) | CCK-id, LA |
| 4.5.2 | SCK OTAR | SCK/SCKX | 2/3-fallback | SCKN, SCK-VN, target algorithm |
| 4.5.3 | GCK OTAR | GCK/GCKX | 3 | GCKN, GCK-VN |
| 4.5.4 | Cipher-key ↔ group address association | GCK↔GSSI | 3 | GCKN, group address |
| 4.5.5 | Notification of key change (D-CK CHANGE DEMAND) | any | 2/3 | new *-VN, class change |
| 4.5.6 | Security class change | — | any | old/new class |
| 4.5.7 | Notification of key in use | any | 2/3 | active *N/*-VN |
| 4.5.8 | GCK/GCKX activation / deactivation | GCK | 3 | GCKN, active flag |
| 4.5.9 | Deletion of SCK/GCK/GSKO | those | 2/3 | identifiers deleted |
| 4.5.10 | AI Key Status Enquiry | any | 2/3 | status response |
| 4.5.12 | OTAR retry mechanism | any | 2/3 | retry/failure signalling |
| 4.5.13 | GSKO OTAR | GSKO/GSKOX | 3 | GSKO-VN |
| 4.5.14 | OTAR interaction & queuing | — | — | ordering |
| 4.5.15 | Session Key for OTAR in visited SwMI | KSO(X) | migration | visited MNI |
| 4.5.16 | AI cipher key transfer across ISI | SCK/CCK/GCK | migration | ISI transfer |

## 2. Sealing (what protects the key in transit)

`STANDARDS-DEFINED` cl. 4.2.4.0c, 4.2.5:

- **Individual SCK OTAR:** SCK sealed with **KSO** using **TA51** (SCK) /
  TA53 (SCKX). KSO derived from K; **KSOX** derived from **K2** via **TA104**
  for the extended track.
- **Group key OTAR:** SCK/GCK sealed under a key derived from **GSKO/GSKOX**
  (EGSKO via TA104). GSKO itself is distributed by its own OTAR (4.5.13).
- **CCK:** mandatory class-3 delivery (4.5.1), sealed under DCK or the
  appropriate KEK.

```mermaid
sequenceDiagram
    participant KMF as SwMI / Key Mgmt
    participant MS
    Note over KMF,MS: Precondition: KSO/KSOX or GSKO established
    KMF->>MS: D-OTAR (SCKN, SCK-VN, SEALED{SCK}_KSO)
    MS->>MS: unseal with locally held KSO (TA52)  %% key never on air in clear
    MS->>KMF: OTAR acknowledgement (status)
    KMF->>MS: D-CK CHANGE DEMAND (activate new *-VN)  %% cl.4.5.5
```

## 3. Failure handling & robustness (cl. 4.5.12, 4.5.14)

- **Retry mechanism** (4.5.12): OTAR delivery can be retried; the engine should
  treat repeated OTAR for the same (SCKN,SCK-VN) as a *retry*, not necessarily an
  anomaly — but an **unusual retry rate** is an anomaly signal.
- **Queuing/interaction** (4.5.14): multiple OTAR operations are ordered; the
  engine tracks ordering to detect out-of-order or interleaved anomalies.
- **Status enquiry** (4.5.10): the SwMI can query key status; a passive observer
  can correlate enquiry↔response to infer provisioning state (metadata only).

## 4. OTAR observability matrix

| Information | Transmitted openly | Transmitted sealed | Derived locally | Never on air | Observable only with lab keys | Not reliably inferable passively |
|-------------|:---:|:---:|:---:|:---:|:---:|:---:|
| SCKN / SCK-VN / GCKN / GCK-VN / GSKO-VN | ✅ | | | | | |
| Target AIE algorithm for a key | ✅ | | | | | |
| Sealed SCK/CCK/GCK bytes | | ✅ | | | | |
| Plaintext SCK/CCK/GCK | | | | ✅ (sealed only) | ✅ (if lab holds KSO) | |
| KSO / KSOX / GSKO plaintext | | | ✅ | ✅ | | |
| Whether an MS *accepted* a key | partial (ack) | | | | | ✅ (ack may be encrypted/absent) |
| Actual crypto period / policy | | | | | | ✅ (policy, not on air) |

## 5. OTAR-relevant vulnerability notes

- **SCK-VN replay (cl. 4.2.4.0b).** The standard says determining a *valid*
  SCK-VN (hence detecting replay) is **outside its scope** → replay protection is
  implementation-defined. `HYPOTHETICAL` research angle (H-3): an implementation
  that does not reject stale SCK-VN could accept a replayed OTAR; the engine
  flags OTAR for an already-seen or decreasing (SCKN, SCK-VN).
- **Multi-cipher key reuse (CVE-2025-52943, `SOURCE-DOCUMENTED`).** OTAR
  distributes the *same* SCK/CCK for use with multiple AIE algorithms, so the
  distribution does not isolate cipher strength. The engine flags a cell that
  advertises multiple AIE algorithms sharing one network key.
- **OTAR ≠ key recovery.** Repeated throughout: observing OTAR gives metadata +
  sealed ciphertext. No Track C tool attempts to unseal without lab-held KEKs.

## 6. What the analysis engine asserts about OTAR

The engine classifies OTAR events into `otar_event_type ∈ {sck_delivery,
cck_delivery, gck_delivery, gsko_delivery, key_change_demand, class_change,
key_deletion, status_enquiry, otar_retry}` and tracks `key_version_metadata`
(SCKN/SCK-VN/GCKN/GCK-VN). It never emits a recovered key and reports sealed
material only as `encryption_state = sealed` with the key bytes elided.
