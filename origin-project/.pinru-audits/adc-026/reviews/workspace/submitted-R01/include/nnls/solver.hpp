#pragma once
#include <vector>
#include <map>
#include <string>
#include <cstdint>
#include <stdexcept>
#include <array>
namespace nnls {
using Id=std::uint64_t;
enum class Kind { Exp, Difference, Prior };
struct Factor {Id id;Kind kind;std::vector<Id> variables;double t,y,weight;std::uint64_t revision=0;};
class Graph {
 std::map<Id,double> variables_;std::map<Id,Factor> factors_;std::uint64_t structure_=0,numeric_=0;
public:
 Graph()=default;Graph(const Graph&)=default;Graph& operator=(const Graph&);
 Graph(Graph&&) noexcept;Graph& operator=(Graph&&) noexcept;
 void add_variable(Id,double);void set_variable(Id,double);void add_factor(Factor);void remove_factor(Id);void set_weight(Id,double);
 const auto& variables()const{return variables_;} const auto& factors()const{return factors_;}
 // Globally unique mutation stamps; unchanged copies retain their stamps.
 std::uint64_t structure_version()const{return structure_;}
 std::uint64_t numeric_version()const{return numeric_;}
};
struct Row {double residual;std::map<Id,double> jacobian;};
Row evaluate(const Factor&,const std::map<Id,double>&);
double cost(const Graph&,const std::map<Id,double>&);
struct Pattern {std::vector<Id> columns,rows;std::map<Id,int> index;std::vector<std::vector<int>> dependencies;};
Pattern analyze(const Graph&);
class StructureCache {
 const Graph* owner_=nullptr;std::uint64_t version_=0;Pattern plan_;
public:
 std::size_t builds=0,hits=0;const Pattern& get(const Graph&);void clear();
};
struct Csr {
 int n=0;std::vector<int> offsets,columns;std::vector<double> values,gradient;
 std::vector<double> multiply(const std::vector<double>&,double damping=0)const;
 double diagonal(int)const;std::size_t bytes()const;
};
Csr linearize(const Graph&,const Pattern&);
struct LinearResult {std::vector<double> step;bool converged=false;int iterations=0;double residual=0;std::string reason;};
LinearResult solve_linear(const Csr&,double damping,double tolerance=1e-10,int max_iterations=0);
struct Trial {bool accepted=false;double old_cost=0,new_cost=0,predicted=0,ratio=0;std::map<Id,double> values;};
Trial assess(const Graph&,const Pattern&,const Csr&,const std::vector<double>&);
struct Options {int max_iterations=100;double gradient_tolerance=1e-9,linear_tolerance=1e-10,initial_damping=1e-3;};
struct Report {std::string status;double initial_cost=0,final_cost=0,gradient_inf=0;int accepted=0,rejected=0,linear_iterations=0;std::size_t pattern_builds=0,pattern_hits=0;};
Report optimize(Graph&,StructureCache&,Options={});
// Owns numerical contributions at exactly the last synchronized parameter point.
// A failed update invalidates the cache; graph mutation during update is unsupported.
// update() synchronizes after edits. Accessors describe that last synchronized
// point; assess() synchronizes automatically and never publishes parameters.
// Returned references are invalidated by the next update()/clear().
class IncrementalCache {
 struct CachedRow {
  Id id=0;std::uint64_t revision=0;
  std::array<int,3> columns{};int size=0;
  std::array<double,3> jacobian{};double residual=0;
 };
 Pattern pattern_;Csr system_;
 std::vector<CachedRow> rows_;
 std::vector<double> point_;
 std::vector<unsigned char> changed_;
 std::vector<unsigned char> matrix_dirty_,gradient_dirty_;
 double cost_=0;bool valid_=false;std::uint64_t version_=0;
 void invalidate_entries(const CachedRow&);
public:
 std::size_t evaluations=0,reused=0,updates=0;
 const Csr& update(const Graph&);
 const std::vector<Id>& columns()const{if(!valid_)throw std::logic_error("unsynchronized cache");return pattern_.columns;}
 double current_cost()const{if(!valid_)throw std::logic_error("unsynchronized cache");return cost_;}
 const Csr& system()const{if(!valid_)throw std::logic_error("unsynchronized cache");return system_;}
 void clear();
};
Trial assess(const Graph&,IncrementalCache&,const std::vector<double>&);
Report optimize(Graph&,IncrementalCache&,Options={});
Graph regression(int groups,int points=32);
}
