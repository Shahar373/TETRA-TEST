/* SPDX-License-Identifier: AGPL-3.0-only */
#include "crc.h"

bool tetra_test_ccitt(const char *bits, size_t count, uint16_t *residue)
{
    uint32_t reg = UINT32_C(0xffff);

    if (residue == NULL || (bits == NULL && count != 0)) {
        return false;
    }
    for (size_t i = 0; i < count; ++i) {
        if (bits[i] != '0' && bits[i] != '1') {
            return false;
        }
        const uint32_t next_bit = (uint32_t)(bits[i] - '0');
        const uint32_t feedback = (reg >> 15) ^ next_bit;
        reg = ((reg << 1) & UINT32_C(0xffff)) ^ (feedback != 0 ? UINT32_C(0x1021) : 0);
    }

    *residue = (uint16_t)reg;
    return true;
}
