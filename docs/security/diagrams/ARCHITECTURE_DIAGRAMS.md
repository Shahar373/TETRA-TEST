# TETRA Security Architecture Diagrams (Track C)

Mermaid sources (render on GitHub). Companion to
[`../SECURITY_ARCHITECTURE.md`](../SECURITY_ARCHITECTURE.md). All relationships
are `STANDARDS-DEFINED` (TS 100 392-7 V4.2.1) unless marked `[synthesis]`.

## D1 — Entities and trust relationships

```mermaid
flowchart LR
    subgraph Mobile domain
      MS[MS / ITSI\nholds K, DCK, SCK set, MGCK, E2EE keys]
    end
    subgraph SwMI
      BS[Base Station / cell\nAIE terminates here; holds ECK]
      AuC[(Authentication Centre\nsole holder of K; issues KS/KS')]
      KMF[(Key Mgmt / OTAR\nSCK,CCK,GCK,GSKO)]
      SW[Switch / MSC]
    end
    MSb[peer MS]
    MS <-->|"AIE link (ECK)"| BS
    BS --- SW
    AuC -. "KS/KS' (K never leaves AuC)" .- BS
    KMF -. "OTAR: sealed keys" .- BS
    SW <-->|"ISI: AI key transfer (cl.4.5.16)"| SWb[(peer SwMI)]
    MS -. "E2EE payload (opaque to SwMI)" .- MSb
```

## D2 — Two independent protection planes

```mermaid
flowchart TB
    subgraph E2EE plane - vendor/TCCA, not ETSI core
      A1[MS A app] -->|E2EE TEK| A2[MS B app]
    end
    subgraph AIE plane - ETSI cl.6
      B1[MS A radio] -->|ECK keystream XOR| B2[BS]
      B2 -->|re-encrypt per hop| B3[BS']
      B3 -->|ECK keystream XOR| B4[MS B radio]
    end
    A1 -.carried over.-> B1
    A2 -.carried over.-> B4
```

## D3 — Security-class decision (which key feeds the KSG)

```mermaid
flowchart TD
    C{Security class?}
    C -->|1| N[No AIE]
    C -->|2| S[ECK ← SCK/SCKX]
    C -->|3| T{Traffic type?}
    T -->|individual| D[ECK ← DCK/DCKX]
    T -->|group| M[ECK ← MGCK = GCK⊕CCK, or CCK if no GCK]
    C -->|3 fallback| F[ECK ← SCK, SCKN 31/32]
    S --> KSG
    D --> KSG
    M --> KSG
    F --> KSG[KSG = selected TEA algorithm\nIV = CN,CC,LA-id,time]
```

## D4 — Authentication → DCK derivation

```mermaid
sequenceDiagram
    participant MS
    participant BS
    participant AuC
    AuC->>BS: KS, KS' (from K)
    BS->>MS: RAND1, RS
    MS->>BS: RES1, RAND2
    BS->>MS: RES2
    Note over MS,BS: DCK1 ← MS-auth, DCK2 ← infra-auth
    Note over MS,BS: unilateral ⇒ unused half = 0 (cl.4.2.1.2)
    Note over MS,BS: DCK = TB4(DCK1,DCK2)  [DCKX = TA14(KS,KS',RAND1,RAND2)]
```

## D5 — OTAR key-distribution (sealed)

```mermaid
sequenceDiagram
    participant KMF
    participant MS
    Note over KMF,MS: KEK (KSO/KSOX or GSKO) pre-established
    KMF->>MS: D-OTAR(SCKN, SCK-VN, SEALED{SCK}_KSO via TA51)
    MS->>MS: unseal locally (TA52) — key never in clear on air
    MS->>KMF: OTAR ack (status)
    KMF->>MS: D-CK CHANGE DEMAND (activate new *-VN, cl.4.5.5)
```

## D6 — Where published weaknesses sit (overlay) `[synthesis]`

```mermaid
flowchart TD
    subgraph Air interface
      IV[Public IV: time/CN/CC/LA-id] -->|CVE-2022-24401 keystream reuse| KS[KSG keystream]
      KS -->|no MAC: CVE-2022-24404 malleability| CT[AIE ciphertext]
      ALG[TEA1 selected] -->|CVE-2022-24402 80→32 bit| KS
      ESI[ESI via TA61] -->|CVE-2022-24403 reversible| ID[identity]
      NETKEY[one SCK/CCK across ciphers] -->|CVE-2025-52943 multi-cipher reuse| CT
      AUTH[auth not bound to traffic in non-class3] -->|CVE-2025-52944 injection| CT
    end
    subgraph E2EE plane
      TEK[E2EE TEK] -->|CVE-2025-52941 128→56 bit, algo ID 135| E2CT[E2EE ciphertext]
      E2CT -->|CVE-2025-52940 voice replay / 52942 SDS replay| E2CT
    end
```
