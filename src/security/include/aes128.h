/* aes128.h - textbook AES-128 block cipher (encrypt + key schedule).
 *
 * Track C uses AES-128 as a REAL, publicly specified primitive that can be
 * validated against the FIPS-197 known-answer vectors. It underpins the
 * "weakened E2EE key" property model (CVE-2025-52941, algorithm ID 135:
 * AES-128 reduced to 56 effective bits). This is NOT a TETRA primitive and does
 * NOT reproduce any vendor E2EE implementation.
 *
 * Reference: NIST FIPS-197, "Advanced Encryption Standard (AES)".
 */
#ifndef TRACKC_AES128_H
#define TRACKC_AES128_H

#include <stdint.h>

#define AES128_BLOCK_BYTES 16
#define AES128_KEY_BYTES   16

/* Expanded key schedule: 11 round keys * 16 bytes. */
typedef struct {
    uint8_t round_key[176];
} aes128_ctx;

/* Expand a 16-byte key into the round-key schedule. */
void aes128_key_schedule(aes128_ctx *ctx, const uint8_t key[AES128_KEY_BYTES]);

/* Encrypt one 16-byte block in place-free form (in -> out). ECB, single block. */
void aes128_encrypt_block(const aes128_ctx *ctx,
                          const uint8_t in[AES128_BLOCK_BYTES],
                          uint8_t out[AES128_BLOCK_BYTES]);

#endif /* TRACKC_AES128_H */
