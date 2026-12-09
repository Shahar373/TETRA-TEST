/* SPDX-License-Identifier: AGPL-3.0-only */
#include "crc.h"

int main(void)
{
    const char message[] = "001100010011001000110011001101000011010100110110001101110011100000111001";
    const char with_crc[] = "001100010011001000110011001101000011010100110110001101110011100000111001"
                            "1101011001001110";
    uint16_t residue = 0;

    if (!tetra_test_ccitt(message, sizeof(message) - 1, &residue) || residue != 0x29b1) {
        return 1;
    }
    if (!tetra_test_ccitt(with_crc, sizeof(with_crc) - 1, &residue) || residue != 0x1d0f) {
        return 2;
    }
    if (tetra_test_ccitt("x", 1, &residue) || residue != 0x1d0f) {
        return 3;
    }
    if (!tetra_test_ccitt(NULL, 0, &residue) || residue != 0xffff) {
        return 4;
    }
    return 0;
}
