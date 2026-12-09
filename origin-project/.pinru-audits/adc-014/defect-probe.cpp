#include "../../adc-014/src/reduce.hpp"
#include <cmath>
#include <iostream>
#include <vector>

int main() {
    std::vector<float> overflow(12, 0);
    overflow[0] = 2e38f; overflow[4] = 2e38f; overflow[8] = -2e38f;
    std::cout << "overflow_reference " << adc014::reference(overflow)
              << " vector_nonfinite " << !std::isfinite(adc014::scalar_tail(overflow)) << "\n";
    std::vector<float> cancellation(12, 0);
    cancellation[0] = 1e8f; cancellation[4] = 1; cancellation[8] = -1e8f;
    std::cout << "cancellation_reference " << adc014::reference(cancellation)
              << " vector_result " << adc014::scalar_tail(cancellation) << "\n";
}
