#include "../../adc-013/src/kernel.hpp"
#include <cmath>
#include <iostream>
#include <limits>

int main() {
    const auto packed = adc013::encode(std::vector<std::int8_t>{7});
    const std::vector<float> scales{std::numeric_limits<float>::max()};
    const auto decoded = adc013::vectorized(packed, 1, scales, 1);
    std::cout << "finite_scale_nonfinite_output " << !std::isfinite(decoded[0]) << "\n";
}
