#pragma once
#include <vector>
#include <map>
#include <string>
#include <cstdint>
#include <stdexcept>
namespace nnls {
using Id=std::uint64_t;
enum class Kind { Exp, Difference, Prior };
struct Factor {Id id;Kind kind;std::vector<Id> variables;double t,y,weight;};
class Graph {
 std::map<Id,double> variables_;std::map<Id,Factor> factors_;std::uint64_t structure_=0,numeric_=0;
public:
 void add_variable(Id,double);void set_variable(Id,double);void add_factor(Factor);void remove_factor(Id);void set_weight(Id,double);
 const auto& variables()const{return variables_;} const auto& factors()const{return factors_;}
 std::uint64_t structure_version()const{return structure_;}std::uint64_t numeric_version()const{return numeric_;}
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
 void multiply_into(const std::vector<double>&,std::vector<double>&,double damping=0)const;
 double diagonal(int)const;std::size_t bytes()const;
};
Csr linearize(const Graph&,const Pattern&);
struct Work {std::size_t multiplies=0, nonzeros=0;};
extern thread_local Work work;
struct LinearResult {std::vector<double> step;bool converged=false;int iterations=0;double residual=0,rhs_norm=0,target=0;std::string reason;};
LinearResult solve_linear(const Csr&,double damping,double tolerance=1e-10,int max_iterations=0);
struct Trial {bool accepted=false;double old_cost=0,new_cost=0,predicted=0,ratio=0;std::map<Id,double> values;};
Trial assess(const Graph&,const Pattern&,const Csr&,const std::vector<double>&);
struct Evidence {double cost=0,predicted=0,linear_residual=0,linear_target=0;bool accepted=false;int linear_iterations=0;const Csr* system=nullptr;const std::vector<double>* step=nullptr;double damping=0;const char* linear_reason="";};
using Observer=void(*)(const Evidence&,void*);
struct Options {int max_iterations=100;double gradient_tolerance=1e-9,linear_tolerance=1e-10,initial_damping=1e-3;Observer observer=nullptr;void* context=nullptr;int max_linear_iterations=0;};
struct Report {std::string status;double initial_cost=0,final_cost=0,gradient_inf=0;int accepted=0,rejected=0,linear_iterations=0;double predicted=0,linear_residual=0,linear_target=0;const char* linear_reason="";std::size_t sparse_multiplies=0,sparse_nonzeros=0;std::size_t pattern_builds=0,pattern_hits=0;};
Report optimize(Graph&,StructureCache&,Options={});
Graph regression(int groups,int points=32);
}
