/* SPDX-License-Identifier: AGPL-3.0-only */
#ifndef TETRA_TEST_CRC_H
#define TETRA_TEST_CRC_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Evaluate a hard-bit ASCII fixture. The destination is written only on success. */
bool tetra_test_ccitt(const char *bits, size_t count, uint16_t *residue);

#endif
