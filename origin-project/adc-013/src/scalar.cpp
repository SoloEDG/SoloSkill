#include "kernel.hpp"

namespace adc013 {
std::vector<float> scalar(std::span<const std::uint8_t> packed, std::size_t count,
                          std::span<const float> scales, std::size_t group_size) {
    validate(packed, count, scales, group_size);
    std::vector<float> out(count);
    for (std::size_t i = 0; i < count; ++i) {
        const int nibble = (packed[i / 2] >> ((i & 1) * 4)) & 15;
        out[i] = static_cast<float>(nibble < 8 ? nibble : nibble - 16) * scales[i / group_size];
    }
    return out;
}
}
