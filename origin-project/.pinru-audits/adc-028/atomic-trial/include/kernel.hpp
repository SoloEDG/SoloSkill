#pragma once
#include <atomic>
#include <cstdint>
#include <functional>
#include <map>
#include <memory>
#include <mutex>
#include <optional>
#include <set>
#include <span>
#include <vector>
namespace adc {
using Id=uint64_t;
struct Block {
 static std::atomic<size_t> live_bytes;
 const std::vector<float> values;
 explicit Block(std::vector<float> v); ~Block();
 Block(const Block&)=delete;
};
struct Row { Id id; uint64_t revision; int attribute; std::shared_ptr<const Block> block; };
class Catalog {
 std::map<Id,Row> rows_;
 std::map<Id,uint64_t> revisions_;
 public:
 const auto& rows() const {return rows_;}
 void put(Id,int,std::shared_ptr<const Block>);
 bool erase(Id);
};
class FilterIndex {
 std::map<int,std::set<Id>> posting_;
 public:
 explicit FilterIndex(const Catalog&);
 const std::set<Id>& ids(int) const;
};
struct Snapshot {
 uint64_t version; size_t dimension; Catalog catalog; FilterIndex filter;
 Snapshot(uint64_t,size_t,Catalog);
};
struct Change {Id id; uint64_t expected; int attribute; std::optional<std::vector<float>> values;};
struct BatchResult {bool committed; uint64_t version; std::vector<Id> conflicts;};
class Store {
 size_t dimension_; mutable std::mutex mutex_; std::shared_ptr<const Snapshot> head_;
 public:
 explicit Store(size_t);
 std::shared_ptr<const Snapshot> pin() const;
 uint64_t put(Id,int,std::vector<float>);
 uint64_t erase(Id);
 BatchResult batch(const std::vector<Change>&);
};
struct Hit {Id id; double distance; bool operator==(const Hit&) const=default;};
bool better(const Hit&,const Hit&);
class TopK {
 size_t k_; std::vector<Hit> hits_;
 public:
 explicit TopK(size_t k):k_(k){}
 void offer(Hit);
 void merge(std::span<const Hit>);
 std::vector<Hit> finish();
};
double distance(std::span<const float>,std::span<const float>);
struct Result {uint64_t version; size_t examined; std::vector<Hit> hits;};
Result search(const Snapshot&,std::span<const float>,size_t,std::optional<int> attribute={},const std::function<void(Id)>& visit={});
}
