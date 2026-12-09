#include "kernel.hpp"
#include <cmath>
#include <stdexcept>

namespace adc013 {
std::vector<std::uint8_t> encode(std::span<const std::int8_t> values) {
    std::vector<std::uint8_t> out((values.size() + 1) / 2, 0);
    for (std::size_t i = 0; i < values.size(); ++i) {
        if (values[i] < -8 || values[i] > 7) throw std::invalid_argument("4 bit range");
        out[i / 2] |= static_cast<std::uint8_t>(values[i] & 15) << ((i & 1) * 4);
    }
    return out;
}

void validate(std::span<const std::uint8_t> packed, std::size_t count,
              std::span<const float> scales, std::size_t group_size) {
    if (!group_size || count > packed.size() * 2 ||
        scales.size() < count / group_size + (count % group_size != 0))
        throw std::invalid_argument("invalid packed count or groups");
    for (float scale : scales) if (!std::isfinite(scale)) throw std::invalid_argument("nonfinite scale");
}
}
