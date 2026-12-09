# Logical channels

| Family | Typical role | Direction and profile |
|---|---|---|
| BSCH | Synchronization; SYNC including D-MLE-SYNC | TMO downlink; π/4-DQPSK sync even on a D8PSK channel as specified in §21.4.4.2 |
| BNCH | SYSINFO broadcast | TMO downlink |
| AACH | Access assignment / usage info | TMO downlink |
| SCH/F, SCH/HD, SCH/HU | Full-slot and half-slot signalling or packet data | TMO, half-downlink and half-uplink direction encoded by suffix |
| STCH | Urgent signalling via traffic stealing | TMO, direction depends on mapped burst |
| TCH/S | Circuit speech user plane | TMO uplink and downlink, codec and stealing context required |
| TCH/7.2, /4.8, /2.4 | Circuit data at specified net rates | TMO phase-modulation profiles |
| BSCH-Q, SCH-Q variants | QAM broadcast and signalling | TMO QAM profile, own coding and framing |

AI §§9.2 and 9.5 map logical channels into TP, CP and UP physical channels. A burst is the physical content of a slot or uplink subslot. A logical channel labels a coded information block; one burst can carry more than one logical channel.

MCCH/ECCH describe control resources and monitoring context. BSCH and AACH describe individual logical channel types. Preserve those fields separately. QAM/DA and DMO remain separate entries in the coverage file.

[Standards index](../../research/etsi/STANDARDS_INDEX.md)
