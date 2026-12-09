# MAC reference

| Family | Service, direction and expected transition | Fields and protection | Source / implementation |
|---|---|---|---|
| SYNC | BS to MS broadcast. Acquires time and serving-cell coordination. | Fixed 60-bit MAC PDU with 29-bit MLE container. Frame values, reserved bit and nested layout verified. | AI §21.4.4.2 Table 21.76, §18.4.2.1. Reference parser plus BSCH channel path. Both upstream sources process the broadcast. |
| SYSINFO / ACCESS-DEFINE | BS to MS broadcast. Updates service capabilities and access settings. | Broadcast structures include subtype and profile-conditional fields. Class indication is context for the security model. | AI §21.4.4 and §23.6. Both upstream sources contain SYSINFO handling, full variations pending. |
| MAC-RESOURCE / MAC-END | BS to MS signalling. Assigns resources or continues/completes a fragmented transfer. | Headers carry length and address/usage context, with conditional allocation and continuation fields. Protected fields depend on explicit mode and applicable PDU. | AI §21.4.3 and §23.5. Both upstream sources have resource and reassembly paths. |
| MAC-ACCESS / MAC-DATA / uplink fragments | MS to BS signalling. Access request, reservation, data and continuation according to slot and transaction. | Uplink-specific header and direction-sensitive length formats. Determine protection using the profile and associated MAC exchange. | AI §21.4.2 and §23.5. Uplink path pending reference validation. |
| AACH and stealing | BS access/usage assignment and traffic-stealing context. | AACH fields depend on frame and usage context. Signalling can replace part of TCH/S; the decoder needs the state before routing. | AI §§8.3.1.1, 9, 21.3/21.4 and 23. Both upstream sources expose lower/upper MAC paths. |

Reference SYNC applies to conventional V+D phase-modulation broadcast. It exposes raw reserved-frame bits plus their applicability flag, without synthesizing reverse links or management state. SYSINFO-DA and SYNC-DA require a separate profile.

[ETSI-to-source map](ETSI_TO_SOURCE_MAP.md) · [Logical channels](LOGICAL_CHANNELS.md)
