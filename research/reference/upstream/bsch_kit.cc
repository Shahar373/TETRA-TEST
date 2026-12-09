#include "mac/mac.h"
#include <iostream>
int main() {
    Tetra::Log log(Tetra::LogLevel::NONE);
    Tetra::Mac mac(&log, nullptr, nullptr, nullptr, nullptr, nullptr, nullptr, true);
    std::string text;
    while (std::cin >> text) {
        if (text.size() != 120) return 1;
        std::vector<uint8_t> bits;
        for (char bit : text) bits.push_back(bit - '0');
        auto descrambled = mac.descramble(bits, 120, 3);
        auto deinterleaved = mac.deinterleave(descrambled, 120, 11);
        auto depunctured = mac.depuncture23(deinterleaved, 120);
        auto decoded = mac.viterbiDecode1614(depunctured);
        for (std::size_t i = 0; i < 60; ++i) std::cout << int(decoded.at(i));
        std::cout << " " << mac.checkCrc16Ccitt(decoded, 76) << "\n";
    }
}
