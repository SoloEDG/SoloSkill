#include <algorithm>
#include <charconv>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <optional>
#include <sstream>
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

struct Revision {
    Id entity;
    Id effective;
    Id group;
    Id seen;
    Id id;
    std::optional<double> value;

    auto identity() const { return std::tie(entity, effective, group); }
    auto order() const { return std::tie(entity, effective, group, seen, id); }
};

std::optional<double> read_observation_value() {
    std::string token;
    if (!(std::cin >> token)) throw std::runtime_error("missing observation value");
    if (token == "-") return std::nullopt;
    std::istringstream parser(token);
    double value;
    if (!(parser >> value) || !parser.eof() || !std::isfinite(value)) {
        throw std::runtime_error("invalid observation value");
    }
    return value == 0 ? 0.0 : value;
}

class ValueCounts {
    struct Node {
        std::size_t count = 0;
        std::size_t left = 0;
        std::size_t right = 0;
    };

    std::vector<Node> nodes{Node{}};
    std::size_t width;

    std::size_t insert(std::size_t root, std::size_t rank, std::size_t lo, std::size_t hi) {
        Node node = nodes[root];
        ++node.count;
        if (hi - lo > 1) {
            const auto mid = lo + (hi - lo) / 2;
            if (rank < mid) node.left = insert(node.left, rank, lo, mid);
            else node.right = insert(node.right, rank, mid, hi);
        }
        nodes.push_back(node);
        return nodes.size() - 1;
    }

public:
    struct Interval {
        std::size_t before = 0;
        std::size_t through = 0;
    };

    explicit ValueCounts(std::size_t width) : width(width) {}

    std::size_t insert(std::size_t root, std::size_t rank) {
        return insert(root, rank, 0, width);
    }

    std::optional<std::size_t> median(Interval all, Interval excluded) const {
        const auto count = delta(all) - delta(excluded);
        if (count == 0) return std::nullopt;
        auto target = (count - 1) / 2;
        std::size_t lo = 0, hi = width;
        while (hi - lo > 1) {
            const auto mid = lo + (hi - lo) / 2;
            const Interval all_left{nodes[all.before].left, nodes[all.through].left};
            const Interval excluded_left{nodes[excluded.before].left, nodes[excluded.through].left};
            const auto left_count = delta(all_left) - delta(excluded_left);
            if (target < left_count) {
                all = all_left;
                excluded = excluded_left;
                hi = mid;
            } else {
                target -= left_count;
                all = {nodes[all.before].right, nodes[all.through].right};
                excluded = {nodes[excluded.before].right, nodes[excluded.through].right};
                lo = mid;
            }
        }
        return lo;
    }

private:
    std::size_t delta(Interval range) const {
        return nodes[range.through].count - nodes[range.before].count;
    }
};

struct CountHistory {
    std::vector<Id> times;
    std::vector<std::size_t> roots{0};

    void append(ValueCounts& counts, Id time, std::size_t rank) {
        times.push_back(time);
        roots.push_back(counts.insert(roots.back(), rank));
    }

    std::size_t through(Id time) const {
        return roots[std::upper_bound(times.begin(), times.end(), time) - times.begin()];
    }

    ValueCounts::Interval between(Id left, Id right) const {
        return {through(left), through(right)};
    }
};

struct EntityCounts {
    CountHistory all;
    std::map<Id, CountHistory> groups;
};

void window_median(std::size_t revisions, std::size_t queries, Id cutoff) {
    std::vector<Revision> visible;
    for (std::size_t read = 0; read < revisions; ++read) {
        const Id entity = read_id();
        const Id group = read_id();
        Revision revision{entity, read_id(), group, read_id(), read_id(), read_observation_value()};
        if (revision.seen <= cutoff) visible.push_back(revision);
    }
    std::sort(visible.begin(), visible.end(), [](const Revision& lhs, const Revision& rhs) {
        return lhs.order() < rhs.order();
    });

    std::vector<const Revision*> active;
    std::vector<double> values;
    for (std::size_t position = 0; position < visible.size(); ++position) {
        const auto& revision = visible[position];
        if (position + 1 < visible.size()) {
            const auto& next = visible[position + 1];
            if (revision.order() == next.order() && revision.value != next.value) {
                throw std::runtime_error("conflicting observation revision");
            }
            if (revision.identity() == next.identity()) continue;
        }
        if (revision.value) {
            active.push_back(&revision);
            values.push_back(*revision.value);
        }
    }
    std::sort(values.begin(), values.end());
    values.erase(std::unique(values.begin(), values.end()), values.end());

    ValueCounts counts(values.size());
    std::map<Id, EntityCounts> index;
    for (const auto* revision : active) {
        const auto rank = std::lower_bound(values.begin(), values.end(), *revision->value) - values.begin();
        auto& entity = index[revision->entity];
        entity.all.append(counts, revision->effective, rank);
        entity.groups[revision->group].append(counts, revision->effective, rank);
    }

    std::cout << std::setprecision(std::numeric_limits<double>::max_digits10);
    for (std::size_t request = 0; request < queries; ++request) {
        const Id entity = read_id();
        const Id group = read_id();
        const Id left = read_id();
        const Id right = read_id();
        const auto entry = index.find(entity);
        if (entry == index.end() || left >= right) {
            std::cout << "-\n";
            continue;
        }
        const auto& history = entry->second;
        const auto own = history.groups.find(group);
        const auto excluded = own == history.groups.end() ? ValueCounts::Interval{}
                                                         : own->second.between(left, right);
        const auto median = counts.median(history.all.between(left, right), excluded);
        if (median) std::cout << values[*median] << '\n';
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
        std::cerr << "feedback-native lookup|window-median|rank\n";
        return 2;
    }
    try {
        const std::string_view mode = argv[1];
        const Id count = read_id();
        const Id limit = read_id();
        if (mode == "lookup") lookup(count,limit);
        else if (mode == "window-median") window_median(count, limit, read_id());
        else if (mode == "rank") rank(count,limit);
        else throw std::runtime_error("unknown command");
        std::string extra;
        if (std::cin >> extra) throw std::runtime_error("unexpected trailing token");
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 2;
    }
}
