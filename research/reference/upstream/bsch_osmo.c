#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <lower_mac/tetra_scramb.h>
#include <lower_mac/tetra_interleave.h>
#include <lower_mac/tetra_conv_enc.h>
#include <lower_mac/viterbi.h>
#include <lower_mac/crc_simple.h>

int main(void) {
    char text[121];
    while (scanf("%120s", text) == 1) {
        uint8_t scrambled[120], deinterleaved[120], depunctured[320], decoded[80];
        if (strlen(text) != 120) return 1;
        for (unsigned int i = 0; i < 120; ++i) scrambled[i] = text[i] - '0';
        tetra_scramb_bits(SCRAMB_INIT, scrambled, 120);
        block_deinterleave(120, 11, scrambled, deinterleaved);
        memset(depunctured, 0xff, sizeof(depunctured));
        tetra_rcpc_depunct(TETRA_RCPC_PUNCT_2_3, deinterleaved, 120, depunctured);
        viterbi_dec_sb1_wrapper(depunctured, decoded, 80);
        for (unsigned int i = 0; i < 60; ++i) putchar('0' + decoded[i]);
        printf(" %d\n", crc16_ccitt_bits(decoded, 76) == 0x1d0f);
    }
}
