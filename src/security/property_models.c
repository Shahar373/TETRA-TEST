/* property_models.c - toy weakness-class demonstrations. See header + boundaries. */
#include "property_models.h"

/* A small avalanche mix (NOT a cryptographic primitive). Deterministic. */
static uint32_t mix32(uint32_t x)
{
    x ^= x >> 16; x *= 0x7feb352dU;
    x ^= x >> 15; x *= 0x846ca68bU;
    x ^= x >> 16;
    return x;
}

uint32_t toy_reduced_prf(uint64_t key, unsigned eff_bits)
{
    uint64_t mask = (eff_bits >= 64) ? ~0ULL : ((1ULL << eff_bits) - 1ULL);
    /* Depends ONLY on the low eff_bits of the key: this is the modelled
     * "reduction" -- the high (nominal-eff) bits are discarded. */
    return mix32((uint32_t)(key & mask));
}

int toy_effective_strength_search(uint64_t secret, unsigned nominal_bits,
                                  unsigned eff_bits,
                                  uint64_t *tries, uint64_t *recovered)
{
    uint64_t target, space, k;
    (void)nominal_bits; /* deliberately unused: search cost is set by eff_bits */
    if (eff_bits > 40) { if (tries) *tries = 0; return 0; } /* keep toy runnable */
    target = toy_reduced_prf(secret, eff_bits);
    space = 1ULL << eff_bits;
    for (k = 0; k < space; ++k) {
        if (toy_reduced_prf(k, eff_bits) == (uint32_t)target) {
            if (tries) *tries = k + 1;
            if (recovered) *recovered = k;
            return 1;
        }
    }
    if (tries) *tries = space;
    return 0;
}

void toy_xor(const uint8_t *a, const uint8_t *b, uint8_t *out, size_t len)
{
    size_t i; for (i = 0; i < len; ++i) out[i] = (uint8_t)(a[i] ^ b[i]);
}

int toy_keystream_reuse_leaks_xor(const uint8_t *p1, const uint8_t *p2,
                                  const uint8_t *ks, size_t len)
{
    size_t i;
    for (i = 0; i < len; ++i) {
        uint8_t c1 = (uint8_t)(p1[i] ^ ks[i]);
        uint8_t c2 = (uint8_t)(p2[i] ^ ks[i]);
        if ((uint8_t)(c1 ^ c2) != (uint8_t)(p1[i] ^ p2[i])) return 0; /* reuse cancels ks */
    }
    return 1;
}

int toy_keystream_reuse_recover_p2(const uint8_t *p1, const uint8_t *p2,
                                   const uint8_t *ks, size_t len,
                                   uint8_t *p2_out)
{
    size_t i;
    for (i = 0; i < len; ++i) {
        uint8_t c1 = (uint8_t)(p1[i] ^ ks[i]);
        uint8_t c2 = (uint8_t)(p2[i] ^ ks[i]);
        /* attacker knows p1 and both ciphertexts: p2 = c2 ^ (c1 ^ p1) */
        p2_out[i] = (uint8_t)(c2 ^ (c1 ^ p1[i]));
    }
    for (i = 0; i < len; ++i) if (p2_out[i] != p2[i]) return 0;
    return 1;
}

int toy_malleability_flip(const uint8_t *plaintext, const uint8_t *ks,
                          const uint8_t *desired_delta, size_t len,
                          uint8_t *forged_plaintext_out)
{
    size_t i;
    /* Attacker has ciphertext c = p ^ ks and wants p ^ delta. With no MAC, it
     * flips c by delta: c' = c ^ delta. On decryption: c' ^ ks = p ^ delta. */
    for (i = 0; i < len; ++i) {
        uint8_t c = (uint8_t)(plaintext[i] ^ ks[i]);
        uint8_t c_forged = (uint8_t)(c ^ desired_delta[i]);
        forged_plaintext_out[i] = (uint8_t)(c_forged ^ ks[i]);
    }
    for (i = 0; i < len; ++i)
        if (forged_plaintext_out[i] != (uint8_t)(plaintext[i] ^ desired_delta[i]))
            return 0;
    return 1;
}

unsigned toy_replay_receiver(const toy_msg *msgs, size_t n, int enforce_seq)
{
    unsigned accepted = 0;
    uint32_t last = 0; int have_last = 0;
    size_t i;
    for (i = 0; i < n; ++i) {
        if (enforce_seq) {
            if (!have_last || msgs[i].seq > last) { accepted++; last = msgs[i].seq; have_last = 1; }
            /* else: stale/duplicate seq -> rejected */
        } else {
            accepted++; /* no binding: every message (incl. replays) accepted */
        }
    }
    return accepted;
}
