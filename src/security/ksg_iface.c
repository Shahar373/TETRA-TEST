/* ksg_iface.c - generic KSG registry. Default: every TEA algorithm is
 * UNSUPPORTED (no backend), so the harness never fabricates TEA keystream. */
#include "ksg_iface.h"
#include <string.h>

static ksg_keystream_fn g_backends[KSG_TEA7 + 1] = {0};

void ksg_register_backend(ksg_algorithm_id id, ksg_keystream_fn fn)
{
    if (id >= KSG_TEA1 && id <= KSG_TEA7)
        g_backends[id] = fn;
}

ksg_status ksg_keystream(ksg_algorithm_id id,
                         const uint8_t *key, size_t key_len,
                         const uint8_t *iv, size_t iv_len,
                         uint8_t *out, size_t len)
{
    if (id < KSG_TEA1 || id > KSG_TEA7 || !out)
        return KSG_STATUS_BAD_PARAM;
    if (!g_backends[id])
        return KSG_STATUS_UNSUPPORTED;   /* honest: no lawful reference impl */
    return g_backends[id](key, key_len, iv, iv_len, out, len);
}

const char *ksg_algorithm_name(ksg_algorithm_id id)
{
    switch (id) {
        case KSG_TEA1: return "TEA1";
        case KSG_TEA2: return "TEA2";
        case KSG_TEA3: return "TEA3";
        case KSG_TEA4: return "TEA4";
        case KSG_TEA5: return "TEA5";
        case KSG_TEA6: return "TEA6";
        case KSG_TEA7: return "TEA7";
        default: return "UNKNOWN";
    }
}
