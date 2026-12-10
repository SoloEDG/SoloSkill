#include <algorithm>
#include <charconv>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <limits>
#include <map>
#include <stdexcept>
#include <string>
#include <string_view>
#include <tuple>
#include <vector>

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

struct Version {
    Id effective;
    Id seen;
    Id id;
};

struct History {
    std::vector<Version> versions;
    std::vector<Id> min_seen;

    void prepare(bool asof) {
        std::sort(versions.begin(), versions.end(), [](const Version& left, const Version& right) {
            return std::tie(left.effective, left.seen, left.id) <
                   std::tie(right.effective, right.seen, right.id);
        });
        if (!asof) return;
        std::size_t leaves = 1;
        while (leaves < versions.size()) leaves *= 2;
        min_seen.resize(2 * leaves, std::numeric_limits<Id>::max());
        for (std::size_t idx = 0; idx < versions.size(); ++idx) {
            min_seen[leaves + idx] = versions[idx].seen;
        }
        for (std::size_t node = leaves - 1; node > 0; --node) {
            min_seen[node] = std::min(min_seen[2 * node], min_seen[2 * node + 1]);
        }
    }

    const Version* rightmost_visible(std::size_t node, std::size_t first, std::size_t last,
                                     std::size_t end, Id cutoff) const {
        if (first >= end || min_seen[node] > cutoff) return nullptr;
        if (last - first == 1) return &versions[first];
        const auto middle = first + (last - first) / 2;
        if (const auto* right = rightmost_visible(2 * node + 1, middle, last, end, cutoff)) {
            return right;
        }
        return rightmost_visible(2 * node, first, middle, end, cutoff);
    }

    const Version* find(Id effective, Id cutoff) const {
        const auto position = std::upper_bound(versions.begin(), versions.end(), effective,
            [](Id time, const Version& version) { return time < version.effective; });
        if (min_seen.empty()) return position == versions.begin() ? nullptr : &*(position - 1);
        return rightmost_visible(1, 0, min_seen.size() / 2, position - versions.begin(), cutoff);
    }
};

void lookup(std::size_t versions, std::size_t queries, bool asof) {
    std::map<Id, History> index;
    for (std::size_t idx = 0; idx < versions; ++idx) {
        const Id entity = read_id();
        index[entity].versions.push_back({read_id(), read_id(), read_id()});
    }
    for (auto& entry : index) entry.second.prepare(asof);
    for (std::size_t idx = 0; idx < queries; ++idx) {
        const Id entity = read_id();
        const Id effective = read_id();
        const Id cutoff = asof ? read_id() : 0;
        const auto history = index.find(entity);
        const auto* version = history == index.end() ? nullptr : history->second.find(effective, cutoff);
        if (version) std::cout << version->id << '\n';
        else std::cout << "-\n";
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
} // namespace

int main(int argc, char** argv) {
    std::ios_base::sync_with_stdio(false);
    std::cin.tie(nullptr);
    if (argc != 2) {
        std::cerr << "feedback-native lookup|lookup-asof|rank\n";
        return 2;
    }
    try {
        const std::string_view mode = argv[1];
        const Id count = read_id();
        const Id limit = read_id();
        if (mode == "lookup" || mode == "lookup-asof") lookup(count, limit, mode == "lookup-asof");
        else if (mode == "rank") rank(count,limit);
        else throw std::runtime_error("unknown command");
        std::string extra;
        if (std::cin >> extra) throw std::runtime_error("unexpected trailing token");
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 2;
    }
}
