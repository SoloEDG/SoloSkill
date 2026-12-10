#pragma once

#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <cstdint>
#include <limits>
#include <ostream>
#include <random>
#include <stdexcept>
#include <vector>

namespace sampling {
using Word = std::uint64_t;
constexpr unsigned binary64_mass_bits = 2098;

struct BinaryWeight {
    Word significand;
    unsigned shift;
};

inline BinaryWeight unpack(double weight) {
    static_assert(sizeof(double) == sizeof(Word) && std::numeric_limits<double>::is_iec559 &&
                  std::numeric_limits<double>::digits == 53);
    const Word bits = std::bit_cast<Word>(weight);
    const unsigned exponent = (bits >> 52) & 0x7ff;
    const Word hidden = Word{1} << 52;
    return {(bits & (hidden - 1)) | (exponent ? hidden : 0), exponent ? exponent - 1 : 0};
}

struct Draw {
    std::size_t index;
    double fraction;
    int exponent;

    void write_probability(std::ostream& output) const {
        if (exponent >= -1021) {
            output << std::ldexp(fraction, exponent);
            return;
        }
        const int blocks = -exponent / 512;
        double scaled = std::ldexp(fraction, exponent + 512 * blocks);
        int decimal_exp = -154 * blocks;
        for (int block = 0; block < blocks; ++block) scaled *= 0x1p-512 * 1e154;
        while (scaled < 1) {
            scaled *= 10;
            --decimal_exp;
        }
        output << scaled << 'e' << decimal_exp;
    }
};

class WeightTree {
public:
    explicit WeightTree(const std::vector<double>& weights)
        : leaves_(std::bit_ceil(weights.size())) {
        unsigned lowest_bit = binary64_mass_bits, end_bit = 0;
        for (const double weight : weights) {
            const auto [significand, shift] = unpack(weight);
            lowest_bit = std::min(lowest_bit, shift + std::countr_zero(significand));
            end_bit = std::max(end_bit, shift + static_cast<unsigned>(std::bit_width(significand)));
        }
        width_ = (end_bit - lowest_bit + std::bit_width(weights.size() - 1) + 63) / 64;
        if (leaves_ > mass_.max_size() / 2 / width_) throw std::length_error("too many candidates");
        mass_.resize(2 * leaves_ * width_);
        for (std::size_t index = 0; index < weights.size(); ++index) {
            auto [significand, shift] = unpack(weights[index]);
            const unsigned zeros = std::countr_zero(significand);
            significand >>= zeros;
            const unsigned offset = shift + zeros - lowest_bit;
            Word* leaf = node(leaves_ + index);
            leaf[offset / 64] = significand << (offset % 64);
            if (offset % 64 != 0) {
                const Word upper = significand >> (64 - offset % 64);
                if (upper) leaf[offset / 64 + 1] = upper;
            }
        }
        for (std::size_t parent = leaves_ - 1; parent != 0; --parent) rebuild(parent);
    }

    Draw draw(std::mt19937_64& random) {
        const Word* total = node(1);
        const std::size_t top = highest(total);
        const Word mask = ~Word{0} >> std::countl_zero(total[top]);
        constexpr auto max_words = (binary64_mass_bits + std::numeric_limits<std::size_t>::digits + 63) / 64;
        std::array<Word, max_words> ticket;
        do {
            for (std::size_t word = 0; word <= top; ++word) ticket[word] = random();
            ticket[top] &= mask;
        } while (!less(ticket.data(), total, top + 1));

        std::size_t position = 1;
        while (position < leaves_) {
            position *= 2;
            const Word* left = node(position);
            if (!less(ticket.data(), left, top + 1)) {
                subtract(ticket.data(), left, top + 1);
                ++position;
            }
        }
        const auto index = position - leaves_;
        const Word* selected = node(position);
        const auto [numerator, numerator_exp] = normalized(selected, highest(selected));
        const auto [denominator, denominator_exp] = normalized(total, top);
        std::fill_n(node(position), width_, Word{0});
        for (position /= 2; position != 0; position /= 2) rebuild(position);
        return {index, numerator / denominator, numerator_exp - denominator_exp};
    }

private:
    Word* node(std::size_t index) { return mass_.data() + index * width_; }

    std::size_t highest(const Word* value) const {
        std::size_t top = width_ - 1;
        while (top != 0 && value[top] == 0) --top;
        return top;
    }

    void rebuild(std::size_t parent) {
        Word* result = node(parent);
        const Word* left = node(2 * parent);
        const Word* right = node(2 * parent + 1);
        Word carry = 0;
        for (std::size_t word = 0; word < width_; ++word) {
            const Word partial = left[word] + right[word];
            result[word] = partial + carry;
            carry = (partial < left[word]) || (result[word] < partial);
        }
    }

    static bool less(const Word* lhs, const Word* rhs, std::size_t width) {
        while (width != 0) {
            --width;
            if (lhs[width] != rhs[width]) return lhs[width] < rhs[width];
        }
        return false;
    }

    static void subtract(Word* lhs, const Word* rhs, std::size_t width) {
        Word borrow = 0;
        for (std::size_t word = 0; word < width; ++word) {
            const Word partial = lhs[word] - rhs[word];
            const Word next = (lhs[word] < rhs[word]) || (partial < borrow);
            lhs[word] = partial - borrow;
            borrow = next;
        }
    }

    struct Normalized {
        double fraction;
        int exponent;
    };

    static Normalized normalized(const Word* value, std::size_t top) {
        const int bits = std::bit_width(value[top]);
        double head = static_cast<double>(value[top]);
        if (top != 0) head += std::ldexp(static_cast<double>(value[top - 1]), -64);
        return {std::ldexp(head, -bits), static_cast<int>(64 * top) + bits};
    }

    std::size_t leaves_;
    std::size_t width_;
    std::vector<Word> mass_;
};
}
