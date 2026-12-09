/* property_models.h - toy demonstrations of GENERAL cryptographic weakness
 * CLASSES relevant to TETRA, using deliberately simplified models.
 *
 * These models demonstrate *properties* (why a weakness class matters). They do
 * NOT implement, attack, or reproduce any TETRA primitive, and prove nothing
 * about any real network. See RESEARCH_BOUNDARIES.md.
 *
 *  - effective key strength      <-> CVE-2022-24402 (TEA1 80->32), CVE-2025-52941 (128->56)
 *  - keystream reuse             <-> CVE-2022-24401 (induced reuse / decryption oracle)
 *  - ciphertext malleability     <-> CVE-2022-24404 (no integrity -> bit-flip)
 *  - replay acceptance           <-> CVE-2025-52940 / -52942 (no replay binding)
 */
#ifndef TRACKC_PROPERTY_MODELS_H
#define TRACKC_PROPERTY_MODELS_H

#include <stddef.h>
#include <stdint.h>

/* ---- Effective key strength ----
 * A toy keyed function that depends only on the low `eff_bits` of a key, even
 * though the key is `nominal_bits` wide (models an export/backdoor reduction).
 */
uint32_t toy_reduced_prf(uint64_t key, unsigned eff_bits);

/* Brute-force the toy_reduced_prf to recover a secret's effective bits.
 * Writes the number of candidate keys tried into *tries and the recovered
 * effective-bit value into *recovered. Returns 1 on success (match found
 * within 2^eff_bits tries), 0 otherwise. Demonstrates search cost = 2^eff_bits
 * independent of nominal_bits. */
int toy_effective_strength_search(uint64_t secret, unsigned nominal_bits,
                                  unsigned eff_bits,
                                  uint64_t *tries, uint64_t *recovered);

/* ---- Keystream reuse ----
 * Given ciphertexts c1 = p1^ks, c2 = p2^ks (SAME keystream ks), recover p1^p2
 * (keystream cancels), then recover p2 given known p1. */
void toy_xor(const uint8_t *a, const uint8_t *b, uint8_t *out, size_t len);
/* Returns 1 iff (c1^c2) == (p1^p2), i.e. keystream reuse leaks the XOR. */
int toy_keystream_reuse_leaks_xor(const uint8_t *p1, const uint8_t *p2,
                                  const uint8_t *ks, size_t len);
/* Recover p2 from c2, known p1, and the leaked relation. Returns 1 on exact
 * recovery of p2. */
int toy_keystream_reuse_recover_p2(const uint8_t *p1, const uint8_t *p2,
                                   const uint8_t *ks, size_t len,
                                   uint8_t *p2_out);

/* ---- Ciphertext malleability (no MAC) ----
 * Flip chosen bits of plaintext by flipping the same bits of ciphertext, with
 * no key. Returns 1 iff the decrypted result equals the attacker's target. */
int toy_malleability_flip(const uint8_t *plaintext, const uint8_t *ks,
                          const uint8_t *desired_delta, size_t len,
                          uint8_t *forged_plaintext_out);

/* ---- Replay ----
 * A toy receiver. Without replay binding it accepts duplicates; with a
 * monotonic sequence check it rejects them. Returns number of messages
 * ACCEPTED. `enforce_seq` selects the hardened behaviour. */
typedef struct { uint32_t seq; uint8_t payload; } toy_msg;
unsigned toy_replay_receiver(const toy_msg *msgs, size_t n, int enforce_seq);

#endif /* TRACKC_PROPERTY_MODELS_H */
