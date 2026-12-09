# Channel coding

AI §§8.1–8.3 describe type-1 logical information, type-2 error-detection and tail (or block-code) outputs, type-3 convolutionally encoded or punctured bits, type-4 after interleaving and type-5 after scrambling. Some channels skip stages. The named interface states which inverse transforms apply.

| Channel | Type-1 | Type-2 | Type-3 → 4 → 5 | Protection and source |
|---|---:|---:|---|---|
| TMO BSCH | 60 | 80 | 120 → 120 → 120 | 16 CRC bits and four zero tails, rate-2/3 RCPC, (120,11) block interleave, fixed BSCH scrambling sequence. AI §8.3.1.2 |
| AACH | 14 | 30 | 30 at type-4 and type-5 | Shortened (30,14) Reed–Muller, no RCPC data path. AI §8.3.1.1 |
| π/4-DQPSK BNCH, SCH/HD, STCH | 124 | 144 | 216 → 216 → 216 | CRC and tails, rate-2/3 RCPC, (216,101) interleave. AI §8.3.1 and Figure 8.6 |
| π/4-DQPSK SCH/HU | 92 | 112 | 168 → 168 → 168 | CRC and tails, rate-2/3 RCPC, (168,13) interleave. AI §8.3.1 and Figure 8.6 |
| π/4-DQPSK SCH/F | 268 | 288 | 432 → 432 → 432 | CRC and tails, rate-2/3 RCPC, (432,103) interleave. AI §8.3.1 and Figure 8.6 |
| TCH/S full speech slot | 2 × 137 | Class-based protection | 432 at type-4 | Speech-specific bit classification, unequal error protection and speech interleaver. EN 300 395-2 §§5–6 |
| QAM signalling | Profile-dependent | CRC/tails as defined per channel | Profile-dependent | Parallel concatenated convolutional coding and specific interleavers. AI §§8.2.3.4, 8.3.2 |

The BSCH decoder starts after extraction of a 120-bit type-5 block. It reverses the known scrambling and permutation, scores observed mother-code outputs without counting punctures as zeros, forces the zero terminal state, and validates the separately recovered CRC. It reports survivor ambiguity and hard-error distance. The fixture generator uses polynomial long division and an encoder rather than the decoder's LFSR array, CRC shift loop and trellis search.

CRC detects errors under its coding model. It can pass for broadcast and channel-decoded ciphertext alike. AIE and end-to-end protection are separate record properties. Training and equalization quality, soft symbol confidence and higher-layer length checks are separate checks.

[Golden vectors](GOLDEN_VECTORS.md) · [Protection boundaries](AIE_PROCESSING_BOUNDARIES.md)
