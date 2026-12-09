# TETRA security architecture

V+D security is defined in EN 300 392-7 V3.5.1. EN 300 396-6 V1.6.1 specifies DMO security and must be consulted for direct-mode use. Air-interface protection is implemented between MS and infrastructure in TMO and has PDU/channel-specific scope. End-to-end ciphering protects content between endpoints, potentially inside a separately protected bearer.

| Concept | Role | Normative entry |
|---|---|---|
| Authentication | MS and infrastructure establish peer assurance according to the selected procedure and capabilities. Authentication is distinct from receipt of a valid channel block. | Security §§4.1, 4.4 |
| SCK | Static Cipher Key provisioned/shared as applicable to Class 2 and applicable DMO use. | §§4.2.4, 4.5.2 and EN 300 396-6 |
| DCK | Derived Cipher Key associated with an individual authentication procedure and the Class 3 relationship. | §4.2.1 |
| CCK | Common Cipher Key used in the Class 3 common context. | §§4.2.3, 4.5.1 |
| GCK / MGCK | Group Cipher Key and Modified Group Cipher Key. MGCK is the group-related air-interface key combining GCK with common context where applicable. | §§4.2.2, 4.5.3, 6.5 |
| OTAR | Over-the-air rekeying and associated distribution, provisioning and activation state. | §§4.2, 4.5 |
| E2EE | Independent endpoint confidentiality and synchronization. | §6.1 and ES 202 109 |

Midnight Blue’s disclosures and the TCCA assessment show why equipment and profile claims require verified policy evidence. Defensive checks should confirm approved algorithm configuration and firmware, key lifecycle controls, explicit layer-by-layer protection state, consistent endpoint E2EE policy where required, and behaviour when the network or terminal changes security state. Use synthetic metadata and vendor-supported conformance mechanisms.

[Midnight Blue research and mitigation summary](https://www.midnightblue.nl/research/2tetra2burst) · [TCCA disclosure assessment](https://tcca.info/tetra/tetra-documentation/research_disclosures/) · [ETSI and TCCA statement](https://www.etsi.org/newsroom/news/2260-etsi-and-tcca-statement-to-tetra-security-algorithms-research-findings-publication-on-24-july-2023/)
