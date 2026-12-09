#include "reduce.hpp"
#include <cassert>
#include <cmath>
#include <iostream>

int main() {
    for (std::size_t count = 0; count <= 257; ++count) {
        auto values = adc014::workload(count + 3);
        for (std::size_t offset = 0; offset < 4; ++offset) {
            const std::span<const float> input(values.data() + offset, count);
            const double expected = adc014::reference(input);
            const double tolerance = 1e-4 + 1e-5 * std::abs(expected);
            for (auto reducer : {adc014::scalar_tail, adc014::masked_tail, adc014::segmented_tail})
                assert(std::abs(reducer(input) - expected) <= tolerance);
        }
    }
    adc014::guard_check();
    std::cout << "length/alignment matrix and guard-page checks passed\n";
}
