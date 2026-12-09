/* ksg_iface.h - generic Key Stream Generator / cipher interface.
 *
 * TETRA Air Interface Encryption uses a KSG (a TEA algorithm) as a stream
 * cipher (TS 100 392-7 cl.6.3). The proprietary TEA1..TEA7 primitives are NOT
 * implemented in this repository (see research/security/RESEARCH_BOUNDARIES.md
 * section 4). This interface lets a lawfully-supplied lab reference
 * implementation be plugged in and validated against lab-supplied vectors.
 *
 * Until a backend is registered for a given algorithm, the harness MUST report
 * it as KSG_STATUS_UNSUPPORTED and MUST NOT fabricate keystream or results.
 */
#ifndef TRACKC_KSG_IFACE_H
#define TRACKC_KSG_IFACE_H

#include <stddef.h>
#include <stdint.h>

typedef enum {
    KSG_TEA1 = 1, KSG_TEA2, KSG_TEA3, KSG_TEA4, KSG_TEA5, KSG_TEA6, KSG_TEA7
} ksg_algorithm_id;

typedef enum {
    KSG_STATUS_OK = 0,
    KSG_STATUS_UNSUPPORTED = 1,   /* no lawful backend registered: do not fabricate */
    KSG_STATUS_BAD_PARAM = 2
} ksg_status;

/* A backend produces `len` bytes of keystream from (key,iv). A lab that
 * lawfully holds a reference implementation registers one of these. */
typedef ksg_status (*ksg_keystream_fn)(const uint8_t *key, size_t key_len,
                                       const uint8_t *iv, size_t iv_len,
                                       uint8_t *out, size_t len);

/* Register a backend for an algorithm id (NULL to clear). */
void ksg_register_backend(ksg_algorithm_id id, ksg_keystream_fn fn);

/* Produce keystream. Returns KSG_STATUS_UNSUPPORTED (and writes nothing) if no
 * backend is registered -- the honest default for TEA1..TEA7 here. */
ksg_status ksg_keystream(ksg_algorithm_id id,
                         const uint8_t *key, size_t key_len,
                         const uint8_t *iv, size_t iv_len,
                         uint8_t *out, size_t len);

const char *ksg_algorithm_name(ksg_algorithm_id id);

#endif /* TRACKC_KSG_IFACE_H */
