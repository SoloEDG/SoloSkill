#include "nnls/solver.hpp"
#include <iostream>
#include <iomanip>
#include <cmath>
#include <algorithm>
using namespace nnls;
double gradient(const Graph& g){auto h=linearize(g,analyze(g));double m=0;for(auto v:h.gradient)m=std::max(m,std::abs(v));return m;}
int main(){std::cout<<std::setprecision(17);
{auto g=regression(1);StructureCache c;Options o;o.max_iterations=1;auto r=optimize(g,c,o);std::cout<<"last_step status="<<r.status<<" accepted="<<r.accepted<<" reported_gradient="<<r.gradient_inf<<" final_gradient="<<gradient(g)<<"\n";}
{auto g=regression(1);StructureCache c;Options o;o.max_iterations=0;auto r=optimize(g,c,o);std::cout<<"zero_budget reported_gradient="<<r.gradient_inf<<" final_gradient="<<gradient(g)<<"\n";}
{Graph g;g.add_variable(1,1);g.add_factor({1,Kind::Prior,{1},0,0,1});StructureCache c;c.get(g);Graph replacement;replacement.add_variable(2,1);replacement.add_factor({2,Kind::Prior,{2},0,0,1});g=replacement;try{auto h=linearize(g,c.get(g));std::cout<<"replacement succeeded\n";}catch(const std::exception&e){std::cout<<"replacement error="<<e.what()<<" hits="<<c.hits<<"\n";}}
{Graph g;g.add_variable(1,1);g.add_variable(2,2);g.add_factor({1,Kind::Prior,{1},0,0,1e200});g.add_factor({2,Kind::Prior,{2},0,0,2e200});g.add_factor({3,Kind::Difference,{1,2},0,0,1e200});auto h=linearize(g,analyze(g));auto lr=solve_linear(h,1e-3);auto r=h.multiply(lr.step,1e-3);double rhsnorm=0,rnorm=0;for(int i=0;i<h.n;i++){r[i]+=h.gradient[i];rhsnorm=std::hypot(rhsnorm,h.gradient[i]);rnorm=std::hypot(rnorm,r[i]);}std::cout<<"large_finite cost="<<cost(g,g.variables())<<" linear_converged="<<lr.converged<<" reported_residual="<<lr.residual<<" robust_relative_residual="<<rnorm/rhsnorm<<"\n";}
{Graph g;g.add_variable(1,3);g.add_factor({1,Kind::Difference,{1,1},0,2,1});StructureCache c;auto r=optimize(g,c);std::cout<<"empty_row status="<<r.status<<" cost="<<r.final_cost<<" value="<<g.variables().at(1)<<"\n";g.remove_factor(1);auto z=optimize(g,c);std::cout<<"unconstrained status="<<z.status<<" cost="<<z.final_cost<<" value="<<g.variables().at(1)<<"\n";}
}
