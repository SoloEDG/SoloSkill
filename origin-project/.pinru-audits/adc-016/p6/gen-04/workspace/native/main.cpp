#include <algorithm>
#include <cerrno>
#include <charconv>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <random>
#include <stdexcept>
#include <string>
#include <string_view>
#include <tuple>
#include <vector>

#include "weight_tree.hpp"

namespace {
using Id = std::uint64_t;

Id read_id() {
    std::string token;
    if (!(std::cin >> token)) throw std::runtime_error("missing integer");
    Id value = 0;
    const auto result = std::from_chars(token.data(), token.data() + token.size(), value);
    if (result.ec != std::errc{} || result.ptr != token.data() + token.size()) {
        throw std::runtime_error("invalid unsigned integer");
    }
    return value;
}

void require_end() {
    std::string extra;
    if (std::cin >> extra) throw std::runtime_error("unexpected trailing token");
}

struct Version {
    Id effective;
    Id seen;
    Id id;
};

void lookup(std::size_t versions, std::size_t queries) {
    std::map<Id, std::vector<Version>> index;
    for (std::size_t i = 0; i < versions; ++i) {
        const Id entity = read_id();
        index[entity].push_back({read_id(), read_id(), read_id()});
    }
    for (auto& [entity, history] : index) {
        std::sort(history.begin(), history.end(), [](const Version& a, const Version& b) {
            return std::tie(a.effective, a.seen, a.id) < std::tie(b.effective, b.seen, b.id);
        });
    }
    for (std::size_t i = 0; i < queries; ++i) {
        const Id entity = read_id();
        const Id effective = read_id();
        const auto history = index.find(entity);
        if (history == index.end()) {
            std::cout << "-\n";
            continue;
        }
        const auto& values = history->second;
        const auto position = std::upper_bound(values.begin(), values.end(), effective,
            [](Id time, const Version& version) { return time < version.effective; });
        if (position == values.begin()) std::cout << "-\n";
        else std::cout << (position - 1)->id << '\n';
    }
}

struct Candidate {
    Id id;
    double score;
};

void rank(std::size_t count, std::size_t limit) {
    std::vector<Candidate> candidates;
    candidates.reserve(count);
    for (std::size_t i = 0; i < count; ++i) {
        const auto id = read_id();
        double score = 0;
        if (!(std::cin >> score) || !std::isfinite(score)) {
            throw std::runtime_error("invalid score");
        }
        candidates.push_back({id, score});
    }
    std::stable_sort(candidates.begin(), candidates.end(), [](const Candidate& a, const Candidate& b) {
        return a.score > b.score;
    });
    for (std::size_t i = 0; i < std::min(count, limit); ++i) {
        std::cout << candidates[i].id << '\n';
    }
}

struct Declaration {
    Id id;
    double weight;
    bool available;
};

double read_weight() {
    std::string token;
    if (!(std::cin >> token) || token.find_first_not_of("0123456789.eE+-") != std::string::npos) {
        throw std::runtime_error("invalid weight");
    }
    char* end = nullptr;
    errno = 0;
    const double weight = std::strtod(token.c_str(), &end);
    if (end != token.data() + token.size() || !std::isfinite(weight) || weight < 0 ||
        (weight == 0 && errno == ERANGE)) {
        throw std::runtime_error("invalid weight");
    }
    return weight;
}

void sample(Id count, Id limit) {
    const Id exposure = read_id();
    const Id seed = read_id();
    const Id positive_count = read_id();
    std::vector<Id> positives;
    for (Id index = 0; index < positive_count; ++index) positives.push_back(read_id());
    std::sort(positives.begin(), positives.end());

    std::vector<Declaration> candidates;
    for (Id index = 0; index < count; ++index) {
        const Id id = read_id();
        const double weight = read_weight();
        const Id available = read_id();
        if (available > 1) throw std::runtime_error("availability must be 0 or 1");
        candidates.push_back({id, weight, available == 1});
    }
    require_end();

    std::sort(candidates.begin(), candidates.end(), [](const Declaration& lhs, const Declaration& rhs) {
        return lhs.id < rhs.id;
    });
    std::vector<Id> ids;
    std::vector<double> weights;
    for (std::size_t begin = 0; begin < candidates.size();) {
        const auto& first = candidates[begin];
        bool available = first.available;
        std::size_t next = begin + 1;
        for (; next < candidates.size() && candidates[next].id == first.id; ++next) {
            if (candidates[next].weight != first.weight) {
                throw std::runtime_error("conflicting weights for candidate " + std::to_string(first.id));
            }
            available = available && candidates[next].available;
        }
        if (available && first.weight > 0 && !std::binary_search(positives.begin(), positives.end(), first.id)) {
            ids.push_back(first.id);
            weights.push_back(first.weight);
        }
        begin = next;
    }
    if (limit == 0 || ids.empty()) return;

    std::seed_seq seed_material{static_cast<std::uint32_t>(seed), static_cast<std::uint32_t>(seed >> 32),
                                static_cast<std::uint32_t>(exposure), static_cast<std::uint32_t>(exposure >> 32)};
    std::mt19937_64 random(seed_material);
    sampling::WeightTree tree(weights);
    std::cout << std::setprecision(std::numeric_limits<double>::max_digits10);
    for (Id index = 0; index < std::min<Id>(limit, ids.size()); ++index) {
        const auto result = tree.draw(random);
        std::cout << ids[result.index] << ' ';
        result.write_probability(std::cout);
        std::cout << '\n';
    }
}
} // namespace

int main(int argc, char** argv) {
    std::ios_base::sync_with_stdio(false);
    std::cin.tie(nullptr);
    if (argc != 2) {
        std::cerr << "feedback-native lookup|rank|sample\n";
        return 2;
    }
    try {
        const std::string_view mode = argv[1];
        const Id count = read_id();
        const Id limit = read_id();
        if (mode == "sample") {
            sample(count, limit);
            return 0;
        }
        if (mode == "lookup") lookup(count,limit);
        else if (mode == "rank") rank(count,limit);
        else throw std::runtime_error("unknown command");
        require_end();
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 2;
    }
}
