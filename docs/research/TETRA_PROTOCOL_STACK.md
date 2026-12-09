# TETRA protocol stack

TMO uses a base station and Switching and Management Infrastructure (SwMI). A mobile's air-interface peer is the network. DMO lets terminals communicate directly, with separate profiles for repeaters and gateways. In TMO, Conventional Access (CA) uses a phase-modulated main carrier and Direct Access (DA) uses a QAM main carrier. DA is an access method within TMO. DMO has its own synchronization, burst maps, MAC and security clauses in EN 300 396.

| Part | Responsibility | Service boundary | Source |
|---|---|---|---|
| Physical radio | Carrier, modulation, synchronization, bursts | Burst bits or soft metrics into lower MAC | AI §§4–7, 9 |
| Lower MAC | Split/join blocks, reverse scrambling/interleave/FEC, report channel validation | TMV-SAP to upper MAC | AI §§8, 23.2 |
| Upper MAC | Access and assignment, channel selection, boundary/fill handling, address and fragmentation state | TMA-SAP LLC signalling, TMB-SAP infrastructure broadcast, TMD-SAP user-plane traffic | AI §§19–21, 23 |
| LLC | Basic or advanced link, SDU carriage, acknowledgement, sequencing and FCS according to selected service | TLA-SAP to MLE | AI §§20.3, 21.2, 22 |
| MLE | Cell and link control, broadcast processing, Layer 3 protocol discrimination | MLE service primitives to CMCE, MM and SNDCP | AI §§17–18 |
| CMCE | Call Control, Supplementary Services and SDS | Control-plane services to applications and higher entities | AI §§11–14 |
| MM | Registration, location update, mobility and authentication-related signalling | MM service primitives with MLE and other entities | AI §§15–16 and Security §4 |
| SNDCP | Packet context and convergence services over MLE | Network service primitives to packet clients | AI §§18.2.4, 28 |
| Speech codec | ACELP source parameters, speech channel protection and reconstructed PCM | TMD-SAP traffic path | EN 300 395-1 §§4–5, EN 300 395-2 §§4–8 |

AI refers to EN 300 392-2 V3.8.1 in these notes. Numbering and applicability must be carried with any mapping, especially for DMO and QAM. The EN 300 395-2 §1 scope and codec provisions distinguish the mandatory baseline ACELP codec from optional AMR. Feature support for packet data, supplementary services, advanced link and TEDS must be read with the relevant service and equipment profile. DMO capability and its repeater/gateway roles have separate profiles. A field marked mandatory in a PDU is required when that PDU is used.

The DMO family divides general design, RF, MS–MS, Type 1 repeater, gateway, security, Type 2 repeater and managed DMO into EN 300 396 parts 1, 2, 3, 4, 5, 6, 7 and 10 respectively. Apply its own procedures when the fixture declares DMO. The standalone reference registry is scoped to V+D TMO.

[Standards index](../../research/etsi/STANDARDS_INDEX.md)
