# Packet data and SNDCP

EN 300 392-2 §28 defines SNDCP services and states, packet data context procedures, and compression/segmentation interactions with LLC. NSAPI identifies a negotiated network service access point. SNDCP does context and convergence work, while LLC and MAC keep separate segmentation and acknowledgement state.

SN-UNITDATA (§28.4.4.14 Table 28.43) consists of the SN PDU type, NSAPI, PCOMP, DCOMP and the N-PDU occupying the rest of the parent PDU length. This parser accepts authorised bit fixtures with the MLE protocol discriminator removed, validates the four 4-bit fields and preserves the network PDU. Nonzero compression selects opaque compressed data. The parser records partial validation for the envelope and does not infer that a payload is IP.

For acknowledged SN-DATA, distinguish send/receive sequence, segmentation state and advanced link context. Collect complete segments by direction and context, validate offsets, lengths and duplicates, and bound reassembly lifetime per the relevant §28.3 and §22 procedures. The project covers one unacknowledged envelope; context activation, compression, IP, segmentation and stateful replay are follow-on work. A truncated envelope produces an error at the first unreadable field.

[Coverage report](COVERAGE_REPORT.md)
