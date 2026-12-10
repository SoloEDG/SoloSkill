#include <algorithm>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <queue>
#include <random>
#include <utility>
#include <vector>

struct Edge {
    int left;
    int right;
    int first;
    int last;
};

struct Feature {
    int moment;
    int id;
};

struct Change {
    int parent;
    int child;
    int old_count;
    Feature feature;
};

class Components {
public:
    explicit Components(std::vector<Feature> features)
        : parent_(features.size()), count_(features.size(), 1), best_(std::move(features)) {
        std::iota(parent_.begin(), parent_.end(), 0);
    }

    int find(int node) const {
        while (parent_[node] != node) node = parent_[node];
        return node;
    }

    size_t checkpoint() const { return changes_.size(); }

    void join(int a, int b) {
        a = find(a);
        b = find(b);
        if (a == b) return;
        if (count_[a] < count_[b]) std::swap(a, b);
        changes_.push_back({a, b, count_[a], best_[a]});
        parent_[b] = a;
        count_[a] += count_[b];
        if (best_[b].moment > best_[a].moment) best_[a] = best_[b];
    }

    Feature best(int node) const { return best_[find(node)]; }

    void restore(size_t checkpoint) {
        while (changes_.size() > checkpoint) {
            auto change = changes_.back();
            changes_.pop_back();
            parent_[change.child] = change.child;
            count_[change.parent] = change.old_count;
            best_[change.parent] = change.feature;
        }
    }

private:
    std::vector<int> parent_;
    std::vector<int> count_;
    std::vector<Feature> best_;
    std::vector<Change> changes_;
};

using Endpoints = std::pair<int, int>;

void add(std::vector<std::vector<Endpoints>>& tree, int pos,
         int start, int end, const Edge& edge) {
    if (end <= edge.first || edge.last <= start) return;
    if (edge.first <= start && end <= edge.last) {
        tree[pos].emplace_back(edge.left, edge.right);
        return;
    }
    int mid = start + (end - start)/2;
    add(tree, 2*pos, start, mid, edge);
    add(tree, 2*pos+1, mid, end, edge);
}

void walk(const std::vector<std::vector<Endpoints>>& tree, int pos, int start,
          int end, Components& members, const std::vector<int>& queries,
          std::vector<int>& output) {
    const auto checkpoint = members.checkpoint();
    for (const auto& [a,b] : tree[pos]) members.join(a,b);
    if (end - start == 1) {
        output[start] = members.best(queries[start]).id;
    } else {
        int mid = start + (end - start)/2;
        walk(tree, 2*pos, start, mid, members, queries, output);
        walk(tree, 2*pos+1, mid, end, members, queries, output);
    }
    members.restore(checkpoint);
}

std::vector<int> batched(const std::vector<Edge>& edges, const std::vector<Feature>& features,
                         const std::vector<int>& queries) {
    int n = static_cast<int>(queries.size());
    std::vector<std::vector<Endpoints>> tree(4*n);
    for (const auto& edge : edges) add(tree, 1, 0, n, edge);
    std::vector<int> output(n);
    Components components(features);
    walk(tree, 1, 0, n, components, queries, output);
    return output;
}

std::vector<int> replay(const std::vector<Edge>& edges, const std::vector<Feature>& features,
                        const std::vector<int>& queries) {
    std::vector<int> output;
    output.reserve(queries.size());
    for (int t = 0; t < static_cast<int>(queries.size()); ++t) {
        Components components(features);
        for (const auto& edge : edges) {
            if (edge.first <= t && t < edge.last) components.join(edge.left, edge.right);
        }
        output.push_back(components.best(queries[t]).id);
    }
    return output;
}

int main() {
    constexpr int entities = 8000;
    constexpr int lookups = 16000;
    constexpr int count = 24000;
    std::mt19937 random(16);
    std::vector<Edge> edges;
    std::vector<Feature> features;
    std::vector<int> queries;
    for (int i = 0; i < entities; ++i) features.push_back({i, i+20000});
    for (int i = 0; i < lookups; ++i) queries.push_back((i % 2) ? random()%entities : 0);
    for (int i = 0; i < count; ++i) {
        int start = random()%lookups;
        int span = 1 + random()%3000;
        edges.push_back({static_cast<int>(random()%entities), static_cast<int>(random()%entities),
                         start, std::min(lookups,start+span)});
    }
    const auto expected = replay(edges, features, queries);
    assert(batched(edges,features,queries) == expected);
    for (int i = 0; i < 7; ++i) {
        auto now = std::chrono::steady_clock::now();
        assert(batched(edges,features,queries) == expected);
        auto end = std::chrono::steady_clock::now();
        std::cout << "interval_batch_ns " << (end-now).count() << '\n';
    }
    for (int i = 0; i < 3; ++i) {
        auto now = std::chrono::steady_clock::now();
        assert(replay(edges,features,queries) == expected);
        auto end = std::chrono::steady_clock::now();
        std::cout << "per_query_rebuild_ns " << (end-now).count() << '\n';
    }
}
