#include "nnls/solver.hpp"
#include <iostream>
#include <iomanip>
#include <cmath>
#include <algorithm>
using namespace nnls;
double fresh_gradient(const Graph& g){auto h=linearize(g,analyze(g));double m=0;for(double x:h.gradient)m=std::max(m,std::abs(x));return m;}
template<class Cache> void check_final(const char* label){for(int n:{0,1}){auto g=regression(1);Cache c;Options o;o.max_iterations=n;auto r=optimize(g,c,o);std::cout<<label<<" attempts="<<n<<" status="<<r.status<<" reported="<<r.gradient_inf<<" fresh="<<fresh_gradient(g)<<'\n';}}
int main(){std::cout<<std::setprecision(17);check_final<StructureCache>("structural");
#ifdef R01
check_final<IncrementalCache>("incremental");
#endif
Graph g;g.add_variable(1,1);g.add_variable(2,2);g.add_factor({1,Kind::Prior,{1},0,0,1e200});g.add_factor({2,Kind::Prior,{2},0,0,2e200});g.add_factor({3,Kind::Difference,{1,2},0,0,1e200});auto h=linearize(g,analyze(g));auto lr=solve_linear(h,1e-3);auto r=h.multiply(lr.step,1e-3);double rn=0,gn=0;for(int i=0;i<h.n;++i){rn=std::hypot(rn,r[i]+h.gradient[i]);gn=std::hypot(gn,h.gradient[i]);}std::cout<<"extreme cost="<<cost(g,g.variables())<<" converged="<<lr.converged<<" reason="<<lr.reason<<" iterations="<<lr.iterations<<" reported_residual="<<lr.residual<<" robust_relative="<<rn/gn<<'\n';}
