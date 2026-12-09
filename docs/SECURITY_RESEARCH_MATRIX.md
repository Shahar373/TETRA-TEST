# Security research matrix

The matrix records the public TETRA:BURST and 2TETRA:2BURST advisories
with defensive review checks. Applicability depends on class, cipher
set, firmware, accepted traffic policy and E2EE implementation.
Checks are offline reviews of documented features or synthetic policy
assertions. This project has performed no exploit confirmation.

**Security references.** ETSI EN 300 392-7 V3.5.0 covers an earlier
TMO security baseline. ETSI TS 100 392-7 V4.1.1 is the Phase 1 model
reference. V4.2.1 and ETSI TR 104 291 V1.1.1 document later security
work and countermeasure context. ETSI EN 300 392-2 V2.3.2 supplies
the air-interface fields in the implemented parser. Vendor E2EE
details depend on the applicable TCCA/SFPG profile and firmware.

[EN 300 392-7 V3.5.0](https://www.etsi.org/deliver/etsi_en/300300_300399/30039207/03.05.00_20/en_30039207v030500a.pdf) ·
[TS 100 392-7 V4.1.1](https://www.etsi.org/deliver/etsi_ts/100300_100399/10039207/04.01.01_60/ts_10039207v040101p.pdf) ·
[TS 100 392-7 V4.2.1](https://www.etsi.org/deliver/etsi_ts/100300_100399/10039207/04.02.01_60/ts_10039207v040201p.pdf) ·
[TR 104 291 V1.1.1](https://www.etsi.org/deliver/etsi_tr/104200_104299/104291/01.01.01_60/tr_104291v010101p.pdf) ·
[TCCA disclosures](https://tcca.info/what_we_do/tetra/tetra_documentation/research_disclosures.aspx)

## TETRA:BURST (2023)

| ID | Component and applicability | Property | Published mitigation | Defensive check | Open question |
| --- | --- | --- | --- | --- | --- |
| CVE-2022-24400 | Authentication-dependent DCK. Relevant to Class 3 contexts using affected behavior. EN/TS Part 7 §4. | Session confidentiality and authenticity | Apply vendor firmware remediation. | Match the laboratory firmware to the vendor bulletin and verify the abstract activation dependency on successful authentication. | Which firmware and authentication profile does the lab use? |
| CVE-2022-24401 | AIE time-input trust. Encrypted links in Classes 2 and 3 where affected. Part 7 §6 and TR §4.3. | Confidentiality and authenticity | Apply radio updates and review key renewal. Track the distinct 2025 follow-up. | Inventory firmware and look for documented time validation in the supported security profile. | Which implementation and countermeasure revision are deployed? |
| CVE-2022-24402 | TEA1 effective key strength. TMO Classes 2 or 3 where TEA1 is enabled. Part 7 §6 and TR §4.5. | Confidentiality and authenticity | Move to an approved alternative and evaluate E2EE. | Compare enabled algorithm IDs in synthetic configuration against the deployment allowlist. | Is TEA1 still enabled anywhere during migration? |
| CVE-2022-24403 | Identity concealment. Affected protected-identity profiles, typically encrypted Classes 2 and 3. Part 7 §6 and TR §4.6. | Subscriber identity privacy | TCCA describes revised identity protection with Set B. Midnight Blue advises longer-term migration and privacy controls. | Check the declared identity-protection profile against the approved suite and use synthetic identifiers in exports. | Which terminals and cells support the revised profile? |
| CVE-2022-24404 | AIE integrity properties. Encrypted Classes 2 and 3 where applicable. Part 7 §6 and TR §4.7. | Message authenticity | Apply vendor firmware remediation. Review application integrity for data traffic. | Verify the lab profile records its message-authentication requirements and what layers provide them. | Is application integrity enforced end to end? |

[Midnight Blue TETRA:BURST](https://www.midnightblue.nl/research/tetraburst)

## 2TETRA:2BURST (2025)

| ID | Component and applicability | Property | Published mitigation | Defensive check | Open question |
| --- | --- | --- | --- | --- | --- |
| CVE-2025-52940 | Sepura Embedded E2EE voice behavior. AIE class alone is insufficient to determine applicability. SFPG/vendor profile. | Voice authenticity and freshness | Consider a scrutinized E2EE implementation. TCCA identifies optional voice anti-replay and combined AIE as mitigations under relevant conditions. | Verify anti-replay capability and configuration from vendor profile and synthetic policy settings. | Which E2EE profile is installed, and which controls are enabled? |
| CVE-2025-52941 | Sepura Embedded E2EE algorithm policy. Independent of AIE class. SFPG/vendor profile. | Confidentiality and integrity | Migrate away from affected reduced-strength E2EE algorithm. | Check the E2EE suite inventory against the approved algorithms and strength floor. | What suite is actually selected by each endpoint? |
| CVE-2025-52942 | E2EE short data service, validated on Sepura. AIE class is contextual. SFPG/vendor profile and EN Part 2 data services. | Message freshness and authenticity | Use a scrutinized E2EE solution or application-level replay protection. TCCA also notes combined AIE in applicable configurations. | Examine documented replay-control settings for the application and confirm an audit alert exists for stale logical events. | Is freshness enforced by the receiving application for the traffic in question? |
| CVE-2025-52943 | AIE multi-cipher common/static key policy. Class 2 SCK and Class 3 CCK contexts as applicable. See TR §4.8 for Set A CCK scope. | Group-traffic confidentiality and integrity | Disable TEA1 and rotate affected AIE keys per Midnight Blue. Keep mixed Set A migration periods short per ETSI. | Review cipher inventory and abstract key-rotation records after the migration. | Is a mixed-cipher configuration still active? Which group profile is in use? |
| CVE-2025-52944 | Message authenticity at the TMO air interface. Consider Class 1 and affected Classes 2/3 policies separately. Part 7 §6 and TR §4.7. | Message authenticity and partial confidentiality | Published measures include encrypted-only acceptance policies where applicable and application integrity/authenticity such as TLS or VPN for data bearers. | Verify configuration exports identify clear-message policy and peer/authenticated application requirements. | Which policies are supported by the actual firmware revision? |
| MBPH-2025-001 | Follow-up to CVE-2022-24401. Encrypted Classes 2/3 using the affected countermeasure implementation. Part 7 §6 and TR §4.3. | Confidentiality and authenticity | Check for later vendor mitigations. Midnight Blue reports an earlier mitigation was insufficient under its test conditions. | Map firmware version to the vendor's current advisory and mark unknown versions explicitly. | Do vendor and independent evaluations agree for the exact version? |

[Midnight Blue 2TETRA:2BURST](https://www.midnightblue.nl/research/2tetra2burst)

## Companion Sepura device advisories

These entries apply to product and firmware rather than an ETSI
security class or a Part 7 edition. Confirm affected versions with
the manufacturer.

| ID | Component | Property | Published mitigation and defensive check | Open question |
| --- | --- | --- | --- | --- |
| CVE-2025-52945 | Sepura Gen 3 file restrictions | Device code integrity | Vendor remediation and physical access controls. Verify asset firmware and access-control records. | Which approved firmware release contains the fix? |
| CVE-2025-8458 | Sepura Gen 3 storage protection | Device code integrity | Vendor remediation and physical access controls. Review removable-storage policy and fleet update state. | Which units and firmware trains are present? |
| MBPH-2025-003 | Sepura key isolation after device compromise | Key confidentiality and traffic integrity | Midnight Blue reports an architectural limit and recommends compensating key-management and lost-device procedures. Review those policies with abstract identifiers. | Which new hardware mitigations are available? |

[Midnight Blue Sepura advisories](https://www.midnightblue.nl/blog/sepura-device-vulnerabilities) ·
[Companion Motorola and TI device inventory](https://www.midnightblue.nl/research/retetra)

The 2023 companion RE:TETRA disclosures are hardware and product
specific. For CVE-2022-25332, CVE-2022-25333 and CVE-2022-25334,
review hardware/ROM inventory and the supplier's secure-boot guidance.
For CVE-2022-26941, CVE-2022-26942, CVE-2022-26943 and
CVE-2022-27813, review the MTM5000 supplier update and affected
release inventory. For CVE-2023-23770 through CVE-2023-23774,
review the EBTS/MBTS management-access and firmware-integrity
support status with the supplier. The classes and ETSI revisions
must be assessed independently of these product-specific bulletins.
[Midnight Blue RE:TETRA](https://www.midnightblue.nl/research/retetra)
