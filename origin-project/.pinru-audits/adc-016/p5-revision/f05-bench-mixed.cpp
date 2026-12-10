#include <algorithm>
#include <bit>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <limits>
#include <map>
#include <numeric>
#include <random>
#include <string>
#include <tuple>
#include <unordered_map>
#include <utility>
#include <vector>

using Mask = std::uint64_t;
using Clock = std::chrono::steady_clock;
constexpr int absent = std::numeric_limits<int>::min();
struct Candidate { int entity, side, first, last, score; };
struct Pick { int score = absent; Mask members = 0; };

void improve(Pick& current, int score, Mask members) {
    auto differing = current.members ^ members;
    if (score > current.score ||
        (score == current.score && differing && (members & (Mask{1} << std::countr_zero(differing))))) {
        current = {score, members};
    }
}

bool conflict(Candidate a, Candidate b) {
    return a.entity == b.entity && a.side != b.side && a.first <= b.last && b.first <= a.last;
}

struct Caps {
    int train, held;
    int states() const { return (train + 1) * (held + 1); }
    int index(int p, int q) const { return p * (held + 1) + q; }
    int limit(int side) const { return side == 0 ? train : held; }
};
using Frontier = std::vector<Pick>;
using Group = std::vector<int>;
using LocalSolver = Frontier (*)(const Group&, const std::vector<Candidate>&, Caps);

Frontier enumerate_all(const Group& rows, const std::vector<Candidate>& data, Caps caps) {
    Frontier out(caps.states());
    for (Mask set = 0; set < (Mask{1} << rows.size()); ++set) {
        int count[2] = {}, sum = 0;
        bool legal = true;
        for (Mask live = set; live && legal; live &= live-1) {
            auto i = std::countr_zero(live);
            const auto a = data[rows[i]];
            sum += a.score;
            legal = ++count[a.side] <= caps.limit(a.side);
            for (Mask rest = live & (live-1); rest && legal; rest &= rest-1) {
                legal = !conflict(a,data[rows[std::countr_zero(rest)]]);
            }
        }
        if (legal) improve(out[caps.index(count[0],count[1])],sum,set);
    }
    return out;
}

struct EnumContext {
    const Group& rows;
    const std::vector<Candidate>& data;
    Caps caps;
    int side;
    const std::vector<int>& few;
    const std::vector<int>& many;
    const std::vector<Mask>& forbidden;
    std::vector<std::unordered_map<Mask,Pick>>& seen;
};

void subsets(const EnumContext& ctx, int start, int count, int score, Mask members, Mask blocked) {
    improve(ctx.seen[count][blocked],score,members);
    if (count == ctx.caps.limit(ctx.side)) return;
    for (int j = start; j < static_cast<int>(ctx.few.size()); ++j) {
        const auto local = ctx.few[j];
        subsets(ctx,j+1,count+1,score + ctx.data[ctx.rows[local]].score,
                members | (Mask{1} << local), blocked | ctx.forbidden[j]);
    }
}

Frontier small_side(const Group& rows, const std::vector<Candidate>& data, Caps caps) {
    std::vector<int> local[2];
    for (int i = 0; i < static_cast<int>(rows.size()); ++i) local[data[rows[i]].side].push_back(i);
    int side = local[0].size() <= local[1].size() ? 0 : 1;
    auto& few = local[side];
    auto& many = local[1-side];
    std::sort(many.begin(),many.end(),[&](int a, int b) {
        return std::pair(-data[rows[a]].score,a) < std::pair(-data[rows[b]].score,b);
    });
    std::vector<Mask> forbidden(few.size());
    for (int i = 0; i < static_cast<int>(few.size()); ++i) {
        for (auto j : many) {
            if (conflict(data[rows[few[i]]],data[rows[j]])) forbidden[i] |= Mask{1} << j;
        }
    }
    Frontier result(caps.states());
    std::vector<std::unordered_map<Mask,Pick>> seen(caps.limit(side)+1);
    subsets({rows,data,caps,side,few,many,forbidden,seen},0,0,0,0,0);
    for (int count = 0; count < static_cast<int>(seen.size()); ++count) {
        for (const auto& [blocked,pick] : seen[count]) {
            int counts[2] = {};
            counts[side] = count;
            auto& opposing = counts[1-side];
            int sum = pick.score;
            Mask selected = pick.members;
            for (int j = 0;; ++j) {
                improve(result[caps.index(counts[0],counts[1])],sum,selected);
                if (opposing == caps.limit(1-side)) break;
                while (j < static_cast<int>(many.size()) && (blocked & (Mask{1} << many[j]))) ++j;
                if (j == static_cast<int>(many.size())) break;
                sum += data[rows[many[j]]].score;
                selected |= Mask{1} << many[j];
                ++opposing;
            }
        }
    }
    return result;
}

Frontier sweep(const Group& rows, const std::vector<Candidate>& data, Caps caps) {
    std::vector<int> order(rows.size()), ends;
    std::iota(order.begin(),order.end(),0);
    for (auto r : rows) ends.push_back(data[r].last);
    std::sort(ends.begin(),ends.end());
    ends.erase(std::unique(ends.begin(),ends.end()),ends.end());
    std::sort(order.begin(),order.end(),[&](int a, int b) {
        return std::pair(data[rows[a]].first,a) < std::pair(data[rows[b]].first,b);
    });
    // A nonzero phase is the live side and its maximum live end.
    const int phase_count = static_cast<int>(2 * ends.size() + 1);
    std::unordered_map<int,Pick> states{{0,{0,0}}}, next;
    for (int i : order) {
        const auto d = data[rows[i]];
        const int end = static_cast<int>(std::lower_bound(ends.begin(),ends.end(),d.last)-ends.begin());
        const int increment = d.side == 0 ? caps.held+1 : 1;
        next.clear();
        for (const auto& [key,pick] : states) {
            auto count = key / phase_count;
            auto phase = key % phase_count;
            if (phase && ends[(phase-1)/2] < d.first) phase = 0;
            improve(next[count*phase_count + phase],pick.score,pick.members);
            const auto current = d.side == 0 ? count/(caps.held+1) : count%(caps.held+1);
            if (current == caps.limit(d.side) || (phase && (phase-1)%2 != d.side)) continue;
            auto keep = phase ? std::max(end,(phase-1)/2) : end;
            improve(next[(count+increment)*phase_count + 1 + 2*keep+d.side],
                    pick.score+d.score,pick.members|(Mask{1}<<i));
        }
        states.swap(next);
    }
    Frontier result(caps.states());
    for (const auto& [key,pick] : states) improve(result[key/phase_count],pick.score,pick.members);
    return result;
}

struct Result {
    int score = absent;
    Group members;
    bool operator==(const Result&) const = default;
};

Result reference(const std::vector<Candidate>& input, Caps caps) {
    Group group(input.size());
    std::iota(group.begin(),group.end(),0);
    const auto p = enumerate_all(group,input,caps).back();
    Result result{p.score,{}};
    for (Mask live = p.members; live; live &= live-1) result.members.push_back(std::countr_zero(live));
    return result;
}

std::vector<Group> decompose(Group rows, const std::vector<Candidate>& data) {
    std::vector<int> parent(data.size());
    for (int node : rows) parent[node] = node;
    auto root = [&](int node) {
        while (parent[node] != node) {
            parent[node] = parent[parent[node]];
            node = parent[node];
        }
        return node;
    };
    std::sort(rows.begin(),rows.end(),[&](int a, int b) { return data[a].first < data[b].first; });
    for (auto a = rows.begin(); a != rows.end(); ++a) {
        for (auto b = a+1; b != rows.end() && data[*b].first <= data[*a].last; ++b) {
            if (data[*a].side != data[*b].side) parent[root(*b)] = root(*a);
        }
    }
    std::map<int,Group> parts;
    for (auto row : rows) parts[root(row)].push_back(row);
    std::vector<Group> answer;
    for (auto& [component,part] : parts) {
        std::sort(part.begin(),part.end());
        answer.push_back(std::move(part));
    }
    return answer;
}

Result plan(const std::vector<Candidate>& input, Caps caps, LocalSolver local) {
    std::map<int,Group> groups;
    for (int i = 0; i < static_cast<int>(input.size()); ++i) groups[input[i].entity].push_back(i);
    std::vector<Result> best(caps.states());
    best[0].score = 0;
    std::vector<Group> work;
    for (auto& [entity,group] : groups) {
        if (group.size() < 64) work.push_back(std::move(group));
        else {
            auto parts = decompose(std::move(group),input);
            for (auto& part : parts) work.push_back(std::move(part));
        }
    }
    for (const auto& group : work) {
        assert(group.size() < 64);
        auto frontier = local(group,input,caps);
        std::vector<std::pair<int, Result>> options;
        for (int j = 1; j < caps.states(); ++j) {
            if (frontier[j].score == absent) continue;
            Result option{frontier[j].score,{}};
            for (Mask live = frontier[j].members; live; live &= live-1) {
                option.members.push_back(group[std::countr_zero(live)]);
            }
            options.emplace_back(j,std::move(option));
        }
        // A prior state has at least one smaller count and is still untouched.
        for (int p = caps.train; p >= 0; --p) {
            for (int q = caps.held; q >= 0; --q) {
                auto& target = best[caps.index(p,q)];
                for (const auto& [count,option] : options) {
                    const int u = count/(caps.held+1), v = count%(caps.held+1);
                    if (p < u || q < v) continue;
                    const auto& old = best[caps.index(p-u,q-v)];
                    if (old.score == absent || old.score+option.score < target.score) continue;
                    Group members;
                    members.reserve(p+q);
                    std::merge(old.members.begin(),old.members.end(),option.members.begin(),
                               option.members.end(),std::back_inserter(members));
                    auto score = old.score+option.score;
                    if (score > target.score || members < target.members) target = {score,std::move(members)};
                }
            }
        }
    }
    return best.back();
}

std::vector<Candidate> fixture(int hot_size, bool balanced) {
    std::mt19937 rng(16);
    std::vector<Candidate> input;
    for (int entity = 0; input.size() < 8000; ++entity) {
        bool hot = entity < 18;
        int n = hot ? hot_size : 3 + static_cast<int>(rng()%5);
        for (int j = 0; j < n && input.size() < 8000; ++j) {
            int side = hot && !balanced ? j>=4 : j%2;
            int first = static_cast<int>(rng()%(hot ? 21 : 180));
            int last = first + static_cast<int>(rng()%(hot ? 20 : 40)) + (hot ? 7 : 0);
            int price = static_cast<int>(rng()%1024)+(hot ? 1024 : 0);
            input.push_back({entity,side,first,last,price});
        }
    }
    std::shuffle(input.begin(),input.end(),rng);
    return input;
}

void measure(const std::string& name, LocalSolver local, const std::vector<Candidate>& input,
             Caps caps, const Result& expected, int repeats = 7) {
    assert(plan(input,caps,local)==expected);
    std::vector<double> times;
    for (int i = 0; i < repeats; ++i) {
        auto at = Clock::now();
        const auto out = plan(input,caps,local);
        auto end = Clock::now();
        assert(out==expected);
        times.push_back(std::chrono::duration<double,std::milli>(end-at).count());
    }
    std::sort(times.begin(),times.end());
    std::cout << name << " min/median/max_ms " << times.front() << " " << times[times.size()/2]
              << " " << times.back() << std::endl;
}

int main(int argc, char** argv) {
    const std::vector<Candidate> witness{{0,0,0,20,100},{0,0,11,12,90},{0,1,2,4,95},{0,1,20,22,97}};
    const Result witness_expected{187,{1,3}};
    assert(reference(witness,{1,1})==witness_expected);
    assert(plan(witness,{1,1},small_side)==witness_expected);
    assert(plan(witness,{1,1},sweep)==witness_expected);
    const std::vector<Candidate> tied{{0,0,0,9,10},{0,1,7,8,11},{0,0,10,11,9},{0,1,12,13,10}};
    const std::vector<Candidate> nested{{0,0,0,20,100},{0,0,11,12,99},{0,1,13,14,97}};
    for (const auto route : {small_side,sweep}) {
        assert((plan(tied,{1,1},route) == Result{20,{0,3}}));
        assert((plan(nested,{2,0},route) == Result{199,{0,1}}));
        assert(plan(nested,{2,1},route) == Result{});
    }
    std::mt19937 rng(1605);
    auto sample = [&](int m) { return static_cast<int>(rng()%m); };
    for (int trial = 0; trial < 450; ++trial) {
        std::vector<Candidate> input;
        int n = sample(17);
        for (int i = 0; i < n; ++i) {
            int first = sample(12);
            input.push_back({sample(4),sample(2),first,first+sample(9),sample(3)});
        }
        auto caps = Caps{sample(5),sample(5)};
        const auto expected = reference(input,caps);
        assert(plan(input,caps,small_side) == expected);
        assert(plan(input,caps,sweep) == expected);
    }
    std::cout << "window witness and 450 full-mask differentials passed" << std::endl;
    if (argc > 1 && std::string(argv[1]) == "check") return 0;
    if (argc > 1 && (std::string(argv[1]) == "stress" || std::string(argv[1]) == "skew")) {
        auto input = fixture(36,std::string(argv[1]) == "stress");
        const auto expected = plan(input,{24,24},sweep);
        measure("balanced_36_small_side",small_side,input,{24,24},expected);
        measure("balanced_36_sweep",sweep,input,{24,24},expected);
        return 0;
    }
    if (argc > 1 && std::string(argv[1]) == "replay") {
        std::vector<Candidate> input;
        Candidate c;
        while (std::cin >> c.entity >> c.side >> c.first >> c.last >> c.score) input.push_back(c);
        const auto expected = plan(input,{24,24},sweep);
        std::cout << "baseline replay marked candidates " << input.size() << std::endl;
        measure("replay_small_side",small_side,input,{24,24},expected);
        measure("replay_sweep",sweep,input,{24,24},expected);
        return 0;
    }
    auto input = fixture(36,false);
    const auto expected = plan(input,{24,24},sweep);
    std::cout << "fixture total " << expected.score << std::endl;
    measure("small_side",small_side,input,{24,24},expected);
    measure("sweep",sweep,input,{24,24},expected);
    auto compact = fixture(18,true);
    const auto compact_answer = plan(compact,{24,24},sweep);
    measure("balanced_18_full_enum",enumerate_all,compact,{24,24},compact_answer,3);
    measure("balanced_18_small_side",small_side,compact,{24,24},compact_answer);
    measure("balanced_18_sweep",sweep,compact,{24,24},compact_answer);
}
