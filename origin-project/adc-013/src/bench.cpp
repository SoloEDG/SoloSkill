#include "kernel.hpp"
#include <chrono>
#include <iostream>
#include <string>

int main() {
    constexpr std::size_t count = 1 << 20;
    std::vector<std::int8_t> values(count);
    for (std::size_t i = 0; i < count; ++i) values[i] = static_cast<std::int8_t>((i * 7) % 16 - 8);
    const auto packed = adc013::encode(values);
    const std::vector<float> scales(count / 64, 0.25f);
    for (auto [name, decode] : {std::pair{"scalar", adc013::Decoder(adc013::scalar)},
                                {"bulk", adc013::Decoder(adc013::bulk)},
                                {"vectorized", adc013::Decoder(adc013::vectorized)}}) {
        double best_ms = 1e9;
        double checksum = 0;
        for (int run = 0; run < 7; ++run) {
            const auto start = std::chrono::steady_clock::now();
            const auto out = decode(packed, count, scales, 64);
            const auto stop = std::chrono::steady_clock::now();
            if (run) best_ms = std::min(best_ms, std::chrono::duration<double, std::milli>(stop - start).count());
            checksum += out[run];
        }
        std::cout << name << " best_ms=" << best_ms
                  << " million_weights_per_s=" << count / best_ms / 1000.0
                  << " checksum=" << checksum << "\n";
    }
}
