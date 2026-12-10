#include <algorithm>
#include <array>
#include <bit>
#include <cassert>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <random>
#include <vector>

using Word = std::uint64_t;
using Wide = __uint128_t;
constexpr int words = 67;
using Bits = std::array<Word, words>;

struct Mantissa {
    Word bits;
    int exponent;
    bool negative;
};

Mantissa decompose(double x) {
    Word raw = std::bit_cast<Word>(x);
    int exponent = (raw >> 52) & 2047;
    Word mantissa = raw & ((Word{1} << 52)-1);
    if (exponent != 0) mantissa |= Word{1} << 52;
    return {mantissa, (exponent ? exponent - 1023 : -1022) - 52, (raw >> 63) != 0};
}

void accumulate(Bits& a, Word value, int i) {
    while (value != 0) {
        Word before = a[i];
        a[i] += value;
        value = a[i] < before ? 1 : 0;
        ++i;
    }
}

void product(Bits& a, Mantissa x, Mantissa y) {
    Wide value = static_cast<Wide>(x.bits) * y.bits;
    int offset = x.exponent + y.exponent + 2148;
    int index = offset / 64;
    int shift = offset % 64;
    Word low = static_cast<Word>(value), high = static_cast<Word>(value >> 64);
    accumulate(a,low << shift,index);
    if (shift) accumulate(a,low >> (64-shift),index+1);
    accumulate(a,high << shift,index+1);
    if (shift) accumulate(a,high >> (64-shift),index+2);
}

bool less(const Bits& a, const Bits& b) {
    return std::lexicographical_compare(a.rbegin(),a.rend(),b.rbegin(),b.rend());
}

struct Score {
    Bits abs;
    bool negative;
    bool operator<(const Score& b) const {
        if (negative != b.negative) return negative;
        return negative ? less(b.abs,abs) : less(abs,b.abs);
    }
};

using Factors = std::vector<std::pair<double,double>>;

Score score(const Factors& factors) {
    Bits plus{}, minus{};
    for (const auto& [vx,vy] : factors) {
        Mantissa x = decompose(vx);
        Mantissa y = decompose(vy);
        product(x.negative==y.negative ? plus : minus,x,y);
    }
    bool negative = less(plus,minus);
    if (negative) std::swap(plus,minus);
    Word carry = 0;
    for (size_t i = 0; i < plus.size(); ++i) {
        Wide right = static_cast<Wide>(minus[i])+carry;
        carry = plus[i]<right;
        plus[i] -= static_cast<Word>(right);
    }
    assert(carry==0);
    return {plus,negative};
}

std::vector<size_t> top(const std::vector<Factors>& rows, size_t k) {
    std::vector<Score> scores;
    scores.reserve(rows.size());
    for (const auto& row : rows) scores.push_back(score(row));
    std::vector<size_t> order(scores.size());
    std::iota(order.begin(),order.end(),0);
    std::partial_sort(order.begin(),order.begin()+k,order.end(),[&](size_t a,size_t b) {
        if (scores[a]<scores[b]) return false;
        if (scores[b]<scores[a]) return true;
        return a<b;
    });
    order.resize(k);
    return order;
}

int main() {
    const double high = std::ldexp(1.0,1000);
    const double tiny = std::ldexp(1.0,-1074);
    auto n = top({{{high,high},{-high,high},{tiny,tiny}},
                  {{high,high},{-high,high}},
                  {{tiny,-tiny}}},3);
    assert((n==std::vector<size_t>{0,1,2}));
    std::vector<Factors> data;
    std::mt19937 rng(16);
    for (int i = 0; i < 12000; ++i) {
        Factors row;
        for (int j = 0; j < 48; ++j) {
            int exponent = (i%5==0) ? int(rng()%2070)-1060 : int(rng()%90)-45;
            double a = std::ldexp((int(rng()%31)-15)/16.0,exponent);
            double b = (int(rng()%31)-15)/16.0;
            row.emplace_back(a,b);
        }
        data.push_back(std::move(row));
    }
    auto expected = top(data,64);
    for (auto& row : data) std::reverse(row.begin(),row.end());
    assert(expected==top(data,64));
    for (int i = 0; i < 7; ++i) {
        auto begin = std::chrono::steady_clock::now();
        auto output = top(data,64);
        auto end = std::chrono::steady_clock::now();
        assert(expected==output);
        std::cout << "exact_top_ns " << (end-begin).count() << '\n';
    }
}
