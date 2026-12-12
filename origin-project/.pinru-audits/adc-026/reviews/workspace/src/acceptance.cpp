#include "nnls/solver.hpp"
#include <cmath>
#include <algorithm>
namespace nnls {
Trial assess(const Graph& g,const Pattern& p,const Csr& h,const std::vector<double>& d){Trial t;t.values=g.variables();t.old_cost=cost(g,g.variables());auto hd=h.multiply(d);long double prediction=0;for(int i=0;i<h.n;++i){prediction-=(long double)h.gradient[i]*d[i]+.5L*d[i]*hd[i];t.values.at(p.columns[i])+=d[i];}t.predicted=double(prediction);
try{t.new_cost=cost(g,t.values);}catch(...){t.new_cost=INFINITY;}
if(t.predicted>0&&std::isfinite(t.new_cost)){t.ratio=(t.old_cost-t.new_cost)/t.predicted;t.accepted=t.new_cost<t.old_cost&&t.ratio>1e-4;}return t;}
Report optimize(Graph& g,StructureCache& cache,Options o){if(o.max_iterations<0||!std::isfinite(o.gradient_tolerance)||o.gradient_tolerance<=0)throw std::invalid_argument("nonlinear options");Report r;r.initial_cost=cost(g,g.variables());r.final_cost=r.initial_cost;double lambda=o.initial_damping;
for(int iter=0;iter<o.max_iterations;++iter){const auto& p=cache.get(g);auto h=linearize(g,p);r.gradient_inf=0;for(auto v:h.gradient)r.gradient_inf=std::max(r.gradient_inf,std::abs(v));if(r.gradient_inf<=o.gradient_tolerance){r.status="converged";break;}auto linear=solve_linear(h,lambda,o.linear_tolerance);r.linear_iterations+=linear.iterations;
if(!linear.converged){lambda=std::min(1e12,lambda*10);++r.rejected;continue;}auto trial=assess(g,p,h,linear.step);if(trial.accepted){for(auto [id,v]:trial.values)g.set_variable(id,v);r.final_cost=trial.new_cost;++r.accepted;lambda=std::max(1e-14,lambda*(trial.ratio>.75?.3:1.));}else{++r.rejected;lambda=std::min(1e12,lambda*4);}}
if(r.status.empty())r.status="iteration_limit";r.pattern_builds=cache.builds;r.pattern_hits=cache.hits;return r;}
}
