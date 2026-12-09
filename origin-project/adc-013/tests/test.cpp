#include "kernel.hpp"
#include <cassert>
#include <cmath>
#include <iostream>
#include <stdexcept>

int main() {
    for (std::size_t count = 0; count <= 129; ++count) {
        std::vector<std::int8_t> values(count);
        for (std::size_t i = 0; i < count; ++i) values[i] = static_cast<std::int8_t>((i * 7) % 16 - 8);
        auto bytes = adc013::encode(values);
        for (std::size_t prefix : {0u, 1u, 3u}) {
            std::vector<std::uint8_t> unaligned(prefix, 0);
            unaligned.insert(unaligned.end(), bytes.begin(), bytes.end());
            const auto input = std::span<const std::uint8_t>(unaligned).subspan(prefix);
            for (std::size_t group : {1u, 7u, 32u}) {
                std::vector<float> scales(count / group + (count % group != 0), 0.25f);
                const auto ref = adc013::scalar(input, count, scales, group);
                const auto bulk = adc013::bulk(input, count, scales, group);
                const auto simd = adc013::vectorized(input, count, scales, group);
                assert(ref == bulk && ref == simd);
                for (std::size_t i = 0; i < count; ++i)
                    assert(std::abs(ref[i] - values[i] * 0.25f) < 1e-6f);
            }
        }
    }
    bool rejected = false;
    try { adc013::scalar({}, 1, { }, 1); }
    catch (const std::invalid_argument&) { rejected = true; }
    assert(rejected);
    std::cout << "4-bit boundary matrix: 1170 cases passed\n";
}
