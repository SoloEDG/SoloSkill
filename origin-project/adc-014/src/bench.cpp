#include "reduce.hpp"
#include <chrono>
#include <iostream>
#include <utility>

int main() {
#if defined(__aarch64__)
    std::cout << "vector_width_float=4\n";
#else
    std::cout << "vector_width_float=1 (scalar fallback)\n";
#endif
    for (std::size_t count : {3u, 15u, 64u, 4097u, 1u << 20}) {
        const auto data = adc014::workload(count);
        for (auto [name, reduce] : {std::pair{"reference", adc014::Reducer(adc014::reference)},
                                    {"scalar_tail", adc014::Reducer(adc014::scalar_tail)},
                                    {"masked_tail", adc014::Reducer(adc014::masked_tail)},
                                    {"segmented_tail", adc014::Reducer(adc014::segmented_tail)}}) {
            const int repetitions = count < 128 ? 10000 : (count < 10000 ? 1000 : 8);
            double best_ns = 1e12;
            volatile double checksum = 0;
            for (int run = 0; run < 9; ++run) {
                const auto start = std::chrono::steady_clock::now();
                for (int repeat = 0; repeat < repetitions; ++repeat)
                    checksum = checksum + reduce(data);
                const auto stop = std::chrono::steady_clock::now();
                if (run) best_ns = std::min(best_ns,
                    std::chrono::duration<double, std::nano>(stop - start).count() / repetitions);
            }
            std::cout << "n=" << count << " " << name << " best_ns_per_call=" << best_ns
                      << " checksum=" << checksum << "\n";
        }
    }
}
