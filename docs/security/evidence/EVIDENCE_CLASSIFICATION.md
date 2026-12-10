# Evidence Classification Scheme

Every technical claim in Track C carries one of the six evidence classes below.
This is the project's central anti-fabrication control. The classes are ordered
from strongest external grounding to weakest; a claim is tagged with the
**highest** class it genuinely satisfies, and no higher.

| Class | Tag | Meaning | What it does **not** mean |
|-------|-----|---------|---------------------------|
| 1 | `STANDARDS-DEFINED` | Stated in an ETSI deliverable we read, with clause reference. | That every network implements it correctly. |
| 2 | `SOURCE-DOCUMENTED` | Stated by a credible external publication (CVE record, Midnight Blue, conference paper) we read. | That we independently reproduced it. |
| 3 | `SOFTWARE-VERIFIED` | Demonstrated by code in this repo whose tests pass (a KAT, a property model, a parser behaviour). | That it holds against a real TETRA primitive or network. |
| 4 | `LAB-VERIFIED` | Reproduced on authorized laboratory RF hardware with known keys. | That it generalizes to all networks/configurations. |
| 5 | `HYPOTHETICAL` | A reasoned hypothesis not yet validated. | Anything confirmed. |
| 6 | `UNKNOWN` | We could not establish the fact from sources available to us. | That the fact is false. |

## Usage rules

1. **Cite the ground.** `STANDARDS-DEFINED` claims cite the document + clause
   (e.g. *TS 100 392-7 V4.2.1, cl. 4.0, Table 4.1*). `SOURCE-DOCUMENTED` claims
   cite the source in `SOURCE_REGISTRY.md`.
2. **Do not promote.** A `SOURCE-DOCUMENTED` CVE does not become
   `SOFTWARE-VERIFIED` because we wrote a *related* toy model. The toy model
   verifies a *property*; the CVE's applicability to TETRA stays
   `SOURCE-DOCUMENTED`.
3. **No LAB-VERIFIED without hardware.** As of the current state, **nothing in
   this repository is `LAB-VERIFIED`.** All RF-dependent items are
   `PENDING (hardware)`. Claiming otherwise is a fabrication.
4. **Degrade honestly.** If a source could not be read (paywall, binary, 404),
   the dependent claim is `UNKNOWN`, not quietly upgraded from memory.

## Current global caveats (true at this snapshot)

- The five **2022** TETRA:BURST CVEs are `SOURCE-DOCUMENTED` and present in NVD
  (verified via the NVD JSON API, 2026-12-09).
- The five **2025** CVE IDs (CVE-2025-52940 … -52944) were **absent from NVD**
  when checked (2026-12-09); they are `SOURCE-DOCUMENTED` from the Midnight Blue
  2TETRA:2BURST page only, and the ID→content binding is not yet
  independently confirmed against a CVE authority. Tagged accordingly.
- `MBPH-2025-001` has **no CVE assigned** (vendor placeholder reference).
- ETSI clause references are taken from **TS 100 392-7 V4.2.1 (2026-04)**, whose
  full text we read. EN 300 392-2 (V3.8.1) and EN 300 396-6 (V1.6.1) bodies were
  read as well. Where a clause number is given it was seen in the document; where
  we are unsure, the claim is marked.
