# LLC reference

LLC wraps a TL-SDU with a basic or advanced link PDU. An LLC frame check sequence, when present, is separate from the lower MAC channel CRC. The address and link context come from the relevant MAC/TMA-SAP service. AIE may protect a signalling payload carried by MAC; parse the LLC fields only within an admitted plaintext fixture.

| Family | Layout and direction | Expected procedure | Coverage |
|---|---|---|---|
| BL-UDATA | 4-bit PDU discriminator followed by TL-SDU. FCS variant has its own discriminator and 32-bit suffix. Both directions. | Unacknowledged connectionless delivery. | Without FCS verified on fixtures. FCS variant documented. |
| BL-DATA / BL-ADATA / BL-ACK | Discriminator with family-specific sequence or receipt fields, TL-SDU when defined, optional FCS variant. Both directions. | Basic acknowledged service advances or acknowledges sequence state. | Static source mapping; no reference state engine. |
| Advanced link, AL-SETUP / AL-DATA / AL-ACK / AL-DISC | Link establishment and data headers depend on assured service, link number and fragment sequence. Both directions. | Set up, segment/reassemble, acknowledge and disconnect according to link state. | Upstream partial. Reference implementation deferred. |

EN 300 392-2 §§20.3, 21.1–21.2, 22.2–22.3 cover service primitives, layout and procedures. In BL-UDATA §21.2.2.4 the unprotected-profile fixture takes the TL-SDU length from its enclosing PDU. The parser preserves arbitrary TL-SDU bits for a separately selected Layer 3 parser.

[ETSI-to-source map](ETSI_TO_SOURCE_MAP.md)
