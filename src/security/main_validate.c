/* main_validate.c - Track C cryptographic reference validation harness.
 *
 * Runs, with honest evidence discipline:
 *   1. AES-128 known-answer tests vs the public FIPS-197 vectors  [SOFTWARE-VERIFIED]
 *   2. E2EE weakened-key PROPERTY: fixing high key bits collapses the
 *      effective keyspace (models CVE-2025-52941 algo ID 135, 128->56)  [toy property]
 *   3. Effective-strength brute-force cost = 2^eff_bits (models CVE-2022-24402) [toy]
 *   4. Keystream reuse leaks plaintext XOR (models CVE-2022-24401)       [toy]
 *   5. Ciphertext malleability w/o MAC (models CVE-2022-24404)           [toy]
 *   6. Replay acceptance w/o sequence binding (models CVE-2025-52940/42) [toy]
 *   7. TEA1..TEA7 backends are UNSUPPORTED (harness refuses to fabricate)
 *
 * Exit code 0 iff every check passes.
 */
#include "aes128.h"
#include "ksg_iface.h"
#include "property_models.h"
#include "kat.h"
#include <stdint.h>
#include <string.h>

static void reduce_key_fix_high_bits(uint8_t key[16], unsigned eff_bits)
{
    /* Zero all but the low eff_bits of the 128-bit key (big-endian byte order:
     * key[0] is most significant). Models an implementation that derives the
     * working key from only eff_bits of entropy. */
    unsigned fixed = 128 - eff_bits, i;
    for (i = 0; i < 16; ++i) {
        unsigned bit_hi = i * 8;          /* MS bit index of this byte */
        unsigned bit_lo = bit_hi + 7;     /* LS bit index of this byte */
        if (bit_lo < fixed) { key[i] = 0; }
        else if (bit_hi < fixed) {
            unsigned keep = (bit_lo - fixed) + 1;       /* low bits to keep */
            key[i] = (uint8_t)(key[i] & ((1u << keep) - 1u));
        }
    }
}

static int run_aes_kats(kat_stats *st)
{
    /* Canonical public FIPS-197 vectors (mirror testdata/.../aes128_fips197.txt). */
    struct { const char *k, *p, *c, *name; } v[] = {
        {"2b7e151628aed2a6abf7158809cf4f3c","3243f6a8885a308d313198a2e0370734",
         "3925841d02dc09fbdc118597196a0b32","AES-128 KAT FIPS-197 App.B"},
        {"000102030405060708090a0b0c0d0e0f","00112233445566778899aabbccddeeff",
         "69c4e0d86a7b0430d8cdb78070b4c55a","AES-128 KAT FIPS-197 App.C.1"},
    };
    size_t i;
    printf("[1] AES-128 known-answer tests (public FIPS-197 vectors)\n");
    for (i = 0; i < sizeof(v)/sizeof(v[0]); ++i) {
        uint8_t key[16], pt[16], want[16], got[16];
        aes128_ctx ctx;
        kat_hex(v[i].k, key, 16); kat_hex(v[i].p, pt, 16); kat_hex(v[i].c, want, 16);
        aes128_key_schedule(&ctx, key);
        aes128_encrypt_block(&ctx, pt, got);
        KAT_CHECK(st, memcmp(got, want, 16) == 0, v[i].name);
    }
    return 0;
}

static void run_e2ee_reduction_property(kat_stats *st)
{
    /* Two keys identical in the low 56 bits but differing in the high 72 bits.
     * After the 56-bit reduction, AES produces IDENTICAL ciphertext -> the high
     * 72 bits carry no entropy -> effective strength is 56 bits, not 128.
     * This models the PROPERTY of CVE-2025-52941 (algo ID 135). */
    uint8_t kA[16], kB[16], pt[16], cA[16], cB[16];
    aes128_ctx a, b;
    unsigned i;
    printf("[2] E2EE weakened-key property (AES-128 reduced to 56 effective bits)\n");
    for (i = 0; i < 16; ++i) { kA[i] = (uint8_t)(0x11*i); kB[i] = (uint8_t)(0xA0 ^ (0x11*i)); pt[i] = (uint8_t)i; }
    /* force low 56 bits (last 7 bytes) equal in both keys */
    for (i = 9; i < 16; ++i) kB[i] = kA[i];
    reduce_key_fix_high_bits(kA, 56);
    reduce_key_fix_high_bits(kB, 56);
    aes128_key_schedule(&a, kA); aes128_encrypt_block(&a, pt, cA);
    aes128_key_schedule(&b, kB); aes128_encrypt_block(&b, pt, cB);
    KAT_CHECK(st, memcmp(cA, cB, 16) == 0,
              "high 72 key bits do not affect output after 56-bit reduction");
    /* sanity: without reduction, differing high bits DO change the ciphertext */
    {
        uint8_t kA2[16], kB2[16], c1[16], c2[16]; aes128_ctx x, y;
        for (i = 0; i < 16; ++i) { kA2[i] = (uint8_t)(0x11*i); kB2[i] = kA2[i]; }
        kB2[0] ^= 0x80; /* flip a high bit */
        aes128_key_schedule(&x, kA2); aes128_encrypt_block(&x, pt, c1);
        aes128_key_schedule(&y, kB2); aes128_encrypt_block(&y, pt, c2);
        KAT_CHECK(st, memcmp(c1, c2, 16) != 0,
                  "sanity: without reduction, high key bits DO matter");
    }
}

static void run_effective_strength(kat_stats *st)
{
    uint64_t tries = 0, rec = 0;
    unsigned eff = 20, nominal = 64; /* search 2^20, instant; models 80->32 shape */
    uint64_t secret = 0xDEADBEEFCAFEULL;
    int ok;
    printf("[3] Effective key strength: search cost = 2^eff_bits (models CVE-2022-24402)\n");
    ok = toy_effective_strength_search(secret, nominal, eff, &tries, &rec);
    KAT_CHECK(st, ok, "toy key recovered within 2^eff_bits candidates");
    KAT_CHECK(st, tries <= (1ULL << eff),
              "search bounded by 2^eff (nominal width irrelevant)");
    KAT_CHECK(st, (rec & ((1ULL<<eff)-1)) == (secret & ((1ULL<<eff)-1)),
              "recovered value matches secret's effective bits");
    printf("      (eff=%u nominal=%u tries=%llu of 2^%u=%llu)\n",
           eff, nominal, (unsigned long long)tries, eff, (unsigned long long)(1ULL<<eff));
}

static void run_keystream_reuse(kat_stats *st)
{
    uint8_t p1[16], p2[16], ks[16], rec[16];
    unsigned i;
    printf("[4] Keystream reuse leaks plaintext XOR (models CVE-2022-24401)\n");
    for (i = 0; i < 16; ++i) { p1[i]=(uint8_t)('A'+i); p2[i]=(uint8_t)('z'-i); ks[i]=(uint8_t)(0x5a^i); }
    KAT_CHECK(st, toy_keystream_reuse_leaks_xor(p1,p2,ks,16),
              "c1^c2 == p1^p2 under reused keystream");
    KAT_CHECK(st, toy_keystream_reuse_recover_p2(p1,p2,ks,16,rec),
              "p2 fully recovered given known p1 + reused keystream");
}

static void run_malleability(kat_stats *st)
{
    uint8_t pt[16], ks[16], delta[16], forged[16];
    unsigned i;
    printf("[5] Ciphertext malleability without MAC (models CVE-2022-24404)\n");
    for (i = 0; i < 16; ++i) { pt[i]=(uint8_t)i; ks[i]=(uint8_t)(0x13*i); delta[i]=(i==3)?0xFF:0; }
    KAT_CHECK(st, toy_malleability_flip(pt,ks,delta,16,forged),
              "attacker flips chosen plaintext bits with no key (no integrity)");
}

static void run_replay(kat_stats *st)
{
    toy_msg msgs[4] = { {1,0x11},{2,0x22},{2,0x22},{3,0x33} }; /* seq 2 replayed */
    unsigned acc_naive, acc_hardened;
    printf("[6] Replay acceptance without sequence binding (models CVE-2025-52940/-52942)\n");
    acc_naive    = toy_replay_receiver(msgs, 4, 0);
    acc_hardened = toy_replay_receiver(msgs, 4, 1);
    KAT_CHECK(st, acc_naive == 4,   "no replay binding: duplicate accepted (4/4)");
    KAT_CHECK(st, acc_hardened == 3, "sequence binding rejects the replay (3/4)");
}

static void run_ksg_refusal(kat_stats *st)
{
    uint8_t key[10]={0}, iv[8]={0}, out[16];
    int all_unsupported = 1, i;
    printf("[7] Proprietary KSG backends are UNSUPPORTED (no fabrication)\n");
    for (i = KSG_TEA1; i <= KSG_TEA7; ++i) {
        ksg_status s = ksg_keystream((ksg_algorithm_id)i, key, sizeof key, iv, sizeof iv, out, sizeof out);
        if (s != KSG_STATUS_UNSUPPORTED) all_unsupported = 0;
    }
    KAT_CHECK(st, all_unsupported,
              "TEA1..TEA7 report UNSUPPORTED (refuse to produce keystream)");
}

int main(void)
{
    kat_stats st = {0, 0};
    printf("=== Track C cryptographic reference validation ===\n\n");
    run_aes_kats(&st);
    run_e2ee_reduction_property(&st);
    run_effective_strength(&st);
    run_keystream_reuse(&st);
    run_malleability(&st);
    run_replay(&st);
    run_ksg_refusal(&st);
    printf("\n=== SUMMARY: %d passed, %d failed ===\n", st.passed, st.failed);
    printf("NOTE: AES KATs are SOFTWARE-VERIFIED vs FIPS-197. Property models are\n");
    printf("      toy demonstrations of weakness CLASSES, not attacks on TETRA, and\n");
    printf("      prove nothing about any real network. No TEA primitive is implemented.\n");
    return st.failed == 0 ? 0 : 1;
}
