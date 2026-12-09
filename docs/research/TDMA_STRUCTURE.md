# TDMA structure

| Unit | Exact composition | Duration |
|---|---|---:|
| Timeslot | 255 phase symbol periods or 34 QAM symbol periods | 85/6 ms |
| Frame | 4 timeslots | 170/3 ms |
| Multiframe | 18 frames | 1.02 s |
| Hyperframe | 60 multiframes | 61.2 s |

AI §§4.5 and 7–9 define the phase reference, timeslot number TN, frame number FN and multiframe number MN. Protocol counters are one-based except when a specific field explicitly encodes an index. In SYNC, the two-bit timeslot field is zero-based, while frame and multiframe values represent 1–18 and 1–60. Frame 18 carries control. The remaining 17 slots per assigned channel per multiframe can carry 17 × 60 ms worth of full-rate speech.

An uplink timeslot may use two subslots. Apply the direction-specific training, guard and tail mapping in AI §9.4. Downlink continuous and discontinuous operation, synchronization and normal bursts have distinct block arrangements. Stealing signalling may replace traffic blocks. RF guard periods and training belong to the burst, so logical bits do not span a whole slot.

DMO uses EN 300 396-2/3 for direct sync/normal burst timing, half-slot and channel assignment. Keep a different mode label and counter context even when payload sizes look familiar.

[Standards index](../../research/etsi/STANDARDS_INDEX.md)
