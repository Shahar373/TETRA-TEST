# TMO cell security classes

| Cell policy | AIE basis | Relevant distinctions |
|---|---|---|
| Class 1 | Clear air-interface operation | Authentication policy is separate. E2EE can still protect application content. |
| Class 2 | SCK-based AIE | Defined ciphering/conformance procedures apply within the selected profile and actual signalling state. |
| Class 3 | DCK and CCK, with optional group-key use | Authentication-based key management plus common context. A Class 3 with GCK case also exists in the security procedures. |

EN 300 392-7 §§4.5.6, 6.2, 6.5 and 6.6 define the class, transition and per-PDU rules. Site class must be recorded independently of the protection of each block. Authentication status, direction and channel context can matter where policy and frame-level protection differ. DMO security is covered by EN 300 396-6 separately. The standalone research projection stores metadata and never guesses a protection status from visit history or CRC.

[Standards index](../../research/etsi/STANDARDS_INDEX.md) · [AIE boundaries](AIE_PROCESSING_BOUNDARIES.md)
