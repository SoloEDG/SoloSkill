#include "reduce.hpp"
#if defined(__aarch64__)
#include <arm_neon.h>
#endif

namespace adc014 {
double scalar_tail(std::span<const float> data) {
    std::size_t consumed = 0;
    double sum = vector_prefix(data, consumed);
    for (std::size_t i = consumed; i < data.size(); ++i) sum += data[i];
    return sum;
}

double masked_tail(std::span<const float> data) {
    std::size_t consumed = 0;
    double sum = vector_prefix(data, consumed);
    if (consumed == data.size()) return sum;
    float safe[4] = {0, 0, 0, 0};
    for (std::size_t i = consumed; i < data.size(); ++i) safe[i - consumed] = data[i];
#if defined(__aarch64__)
    const float32x4_t lanes = vld1q_f32(safe);
    return sum + vgetq_lane_f32(lanes, 0) + vgetq_lane_f32(lanes, 1) +
           vgetq_lane_f32(lanes, 2) + vgetq_lane_f32(lanes, 3);
#else
    for (float value : safe) sum += value;
    return sum;
#endif
}

double segmented_tail(std::span<const float> data) {
    std::size_t consumed = 0;
    double sum = 0;
    for (; consumed + 16 <= data.size(); consumed += 16) {
        std::size_t used = 0;
        sum += vector_prefix(data.subspan(consumed, 16), used);
        if (!used) {
            for (float value : data.subspan(consumed, 16)) sum += value;
        }
    }
    sum += scalar_tail(data.subspan(consumed));
    return sum;
}
}
