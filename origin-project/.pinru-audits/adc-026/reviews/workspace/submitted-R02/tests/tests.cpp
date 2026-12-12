#include "nnls/solver.hpp"
#include <cmath>
#include <iostream>
#include <stdexcept>
using namespace nnls;
void require(bool x,const char* m){if(!x)throw std::runtime_error(m);}
int main(){int checks=0;
 auto g=regression(3,24);auto f=g.factors().begin()->second;auto row=evaluate(f,g.variables());
 for(auto [id,j]:row.jacobian){auto p=g.variables(),m=p;p[id]+=1e-6;m[id]-=1e-6;double fd=(evaluate(f,p).residual-evaluate(f,m).residual)/2e-6;require(std::abs(fd-j)<1e-7,"jacobian");}++checks;
 StructureCache cache;auto plan=cache.get(g);auto h=linearize(g,plan);auto lr=solve_linear(h,.01);require(lr.converged,"linear convergence");++checks;
 auto a=h.multiply(lr.step,.01);double sq=0;for(int i=0;i<h.n;++i)sq+=(a[i]+h.gradient[i])*(a[i]+h.gradient[i]);require(std::sqrt(sq)<1e-7,"true residual");++checks;
 auto old=g.variables();std::vector<double> bad(h.n,1000);auto t=assess(g,plan,h,bad);require(!t.accepted&&g.variables()==old,"rejected step atomic");++checks;
 auto r=optimize(g,cache);require(r.status=="converged"&&r.final_cost<1e-15,"nonlinear convergence");++checks;
 auto builds=cache.builds;g.set_weight(g.factors().begin()->first,2);cache.get(g);require(cache.builds==builds,"numeric edit pattern reuse");++checks;
 auto id=g.factors().begin()->first;g.remove_factor(id);cache.get(g);require(cache.builds==builds+1,"remove invalidation");++checks;
 g.add_factor({999999,Kind::Prior,{1},0,1.7,.2});cache.get(g);require(cache.builds==builds+2,"add invalidation");++checks;
 auto fresh=analyze(g);auto x=linearize(g,cache.get(g)),y=linearize(g,fresh);require(x.values==y.values&&x.gradient==y.gradient,"cold rebuild equivalence");++checks;
 auto z=regression(1);Options o;o.max_iterations=0;auto rz=optimize(z,cache,o);require(rz.status=="iteration_limit","limit is not convergence");++checks;
 Graph alias;alias.add_variable(1,2);alias.add_factor({1,Kind::Difference,{1,1},0,0,1});require(evaluate(alias.factors().at(1),alias.variables()).jacobian.at(1)==0,"alias derivative sum");++checks;
 bool caught=false;try{g.add_factor({999999,Kind::Prior,{1},0,2,1});}catch(const std::exception&){caught=true;}require(caught,"duplicate factor");++checks;
 caught=false;try{g.add_factor({1,Kind::Prior,{9999999},0,2,1});}catch(const std::exception&){caught=true;}require(caught,"dangling variable");++checks;
 std::cout<<"{\"checks\":"<<checks<<",\"status\":\"pass\",\"cost\":"<<r.final_cost<<"}\n";
}
