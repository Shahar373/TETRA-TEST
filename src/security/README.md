# Track C — Cryptographic Reference Validation (C)

Portable C99, no dependencies. Build + run:

```sh
make -C src/security test     # from repo root
# or, in this directory:
make test
```

Exit code is 0 iff every check passes. Current status: **13/13 pass**.

## What this is (and is not)

| Component | Evidence class | Notes |
|-----------|----------------|-------|
| `aes128.c` | **SOFTWARE-VERIFIED** | Textbook AES-128 (FIPS-197). Validated by `main_validate.c` against the **public FIPS-197 App.B and App.C.1** known-answer vectors (`testdata/security/vectors/aes128_fips197.txt`). A real, citable primitive. |
| E2EE 56-bit reduction property | toy property | Uses the *validated* AES to show that fixing the high 72 key bits collapses the effective keyspace to 56 bits — the *property* behind CVE-2025-52941 (algo ID 135). Does **not** reproduce Sepura E2EE. |
| `property_models.c` | toy properties | Effective key strength (CVE-2022-24402), keystream reuse (CVE-2022-24401), malleability (CVE-2022-24404), replay (CVE-2025-52940/42). Standard cryptographic facts on toy data. |
| `ksg_iface.c` | refusal-by-default | Generic KSG interface. TEA1..TEA7 are **UNSUPPORTED**; the harness refuses to fabricate keystream for them. A lab may register a lawfully-obtained reference backend. |

## Hard boundaries (see `research/security/RESEARCH_BOUNDARIES.md`)

- **No TEA/TAA1 primitive is implemented here.** `ksg_keystream()` returns
  `KSG_STATUS_UNSUPPORTED` for every TEA algorithm until a lawful backend is
  registered by a lab.
- The toy models demonstrate **weakness classes**, not attacks on TETRA. A
  passing suite proves a property of *this code*, never that any real network is
  (in)secure.
- The effective-strength brute force uses a small toy keyspace (2^20) so it runs
  instantly; it demonstrates that search cost is set by *effective* bits, not
  nominal width. It does **not** brute-force AES or TEA.

## Files
- `include/aes128.h`, `aes128.c` — AES-128 encrypt + key schedule.
- `include/ksg_iface.h`, `ksg_iface.c` — generic KSG registry (refuses TEA).
- `include/property_models.h`, `property_models.c` — toy weakness-class models.
- `include/kat.h` — tiny KAT/assertion harness.
- `main_validate.c` — runs all checks, prints a report, exits non-zero on failure.
