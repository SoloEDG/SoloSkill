#include "kernel.hpp"

namespace adc013 {
std::vector<float> bulk(std::span<const std::uint8_t> packed, std::size_t count,
                        std::span<const float> scales, std::size_t group_size) {
    validate(packed, count, scales, group_size);
    std::vector<float> out(count);
    for (std::size_t byte = 0; byte < (count + 1) / 2; ++byte) {
        const std::uint8_t both = packed[byte];
        const int low = both & 15;
        const std::size_t index = byte * 2;
        out[index] = static_cast<float>(low < 8 ? low : low - 16) * scales[index / group_size];
        if (index + 1 < count) {
            const int high = both >> 4;
            out[index + 1] = static_cast<float>(high < 8 ? high : high - 16) *
                             scales[(index + 1) / group_size];
        }
    }
    return out;
}
}
