#include "reduce.hpp"
#if defined(__aarch64__)
#include <arm_neon.h>
#endif

namespace adc014 {
double vector_prefix(std::span<const float> data, std::size_t& consumed) {
#if defined(__aarch64__)
    float32x4_t lanes = vdupq_n_f32(0.0f);
    consumed = 0;
    for (; consumed + 4 <= data.size(); consumed += 4)
        lanes = vaddq_f32(lanes, vld1q_f32(data.data() + consumed));
    return static_cast<double>(vgetq_lane_f32(lanes, 0)) +
           vgetq_lane_f32(lanes, 1) + vgetq_lane_f32(lanes, 2) +
           vgetq_lane_f32(lanes, 3);
#else
    consumed = 0;
    (void)data;
    return 0;
#endif
}
}
