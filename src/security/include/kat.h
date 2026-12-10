/* kat.h - minimal known-answer-test / assertion harness for the C validation
 * binary. Prints one line per check and tracks pass/fail counts. */
#ifndef TRACKC_KAT_H
#define TRACKC_KAT_H

#include <stdio.h>
#include <string.h>

typedef struct { int passed; int failed; } kat_stats;

#define KAT_CHECK(stats, cond, name) do {                                   \
    if (cond) { (stats)->passed++; printf("  [PASS] %s\n", (name)); }       \
    else      { (stats)->failed++; printf("  [FAIL] %s\n", (name)); }       \
} while (0)

/* parse an ascii hex string into bytes; returns number of bytes. */
static inline size_t kat_hex(const char *hex, unsigned char *out, size_t max)
{
    size_t n = 0;
    while (hex[0] && hex[1] && n < max) {
        unsigned v; sscanf(hex, "%2x", &v); out[n++] = (unsigned char)v; hex += 2;
    }
    return n;
}

#endif /* TRACKC_KAT_H */
