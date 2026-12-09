#pragma once
#include <cstddef>
#include <cstdint>
#include <span>
#include <vector>

namespace adc013 {
using Decoder = std::vector<float> (*)(std::span<const std::uint8_t>, std::size_t,
                                         std::span<const float>, std::size_t);
std::vector<std::uint8_t> encode(std::span<const std::int8_t> values);
std::vector<float> scalar(std::span<const std::uint8_t> packed, std::size_t count,
                          std::span<const float> scales, std::size_t group_size);
std::vector<float> bulk(std::span<const std::uint8_t> packed, std::size_t count,
                        std::span<const float> scales, std::size_t group_size);
std::vector<float> vectorized(std::span<const std::uint8_t> packed, std::size_t count,
                              std::span<const float> scales, std::size_t group_size);
void validate(std::span<const std::uint8_t> packed, std::size_t count,
              std::span<const float> scales, std::size_t group_size);
}
