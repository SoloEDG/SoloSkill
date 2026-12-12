#include "nnls/solver.hpp"
#include <cmath>
#include <algorithm>
namespace nnls {
static Trial assess_known(const Graph& g,const Pattern& p,const Csr& h,const std::vector<double>& d,double old_cost){Trial t;t.values=g.variables();t.old_cost=old_cost;auto hd=h.multiply(d);long double prediction=0;for(int i=0;i<h.n;++i){prediction-=(long double)h.gradient[i]*d[i]+.5L*d[i]*hd[i];t.values.at(p.columns[i])+=d[i];}t.predicted=double(prediction);
try{t.new_cost=cost(g,t.values);}catch(...){t.new_cost=INFINITY;}
if(t.predicted>0&&std::isfinite(t.new_cost)){t.ratio=(t.old_cost-t.new_cost)/t.predicted;t.accepted=t.new_cost<t.old_cost&&t.ratio>1e-4;}return t;}
Trial assess(const Graph& g,const Pattern& p,const Csr& h,const std::vector<double>& d){return assess_known(g,p,h,d,cost(g,g.variables()));}
Report optimize(Graph& g,StructureCache& cache,Options o){
 if(o.max_iterations<0||o.max_linear_iterations<0||!std::isfinite(o.gradient_tolerance)||o.gradient_tolerance<=0||!std::isfinite(o.linear_tolerance)||o.linear_tolerance<=0||!std::isfinite(o.initial_damping)||o.initial_damping<=0)throw std::invalid_argument("nonlinear options");
 Report r;auto start=work;r.initial_cost=cost(g,g.variables());r.final_cost=r.initial_cost;double lambda=o.initial_damping;
 const auto& p=cache.get(g);auto h=linearize(g,p);
 auto gradient=[&](){r.gradient_inf=0;for(double v:h.gradient)r.gradient_inf=std::max(r.gradient_inf,std::abs(v));};
 gradient();
 for(int iter=0;iter<o.max_iterations;++iter){
  if(r.gradient_inf<=o.gradient_tolerance){r.status="converged";break;}
  double tolerance=o.linear_tolerance;
  auto linear=solve_linear(h,lambda,tolerance,o.max_linear_iterations);
  r.linear_iterations+=linear.iterations;r.linear_residual=linear.residual;r.linear_target=linear.target;r.linear_reason=linear.converged?"residual":(linear.reason=="iteration_limit"?"iteration_limit":(linear.reason=="breakdown"?"breakdown":"nonpositive_curvature"));r.predicted=0;
  double used_damping=lambda;bool accepted=false;
  if(!linear.converged){lambda=std::min(1e12,lambda*10);++r.rejected;}
  else{
   auto trial=assess_known(g,p,h,linear.step,r.final_cost);r.predicted=trial.predicted;
   if(trial.accepted){for(auto [id,v]:trial.values)g.set_variable(id,v);r.final_cost=trial.new_cost;++r.accepted;accepted=true;lambda=std::max(1e-14,lambda*(trial.ratio>.75?.3:1.));}
   else{++r.rejected;lambda=std::min(1e12,lambda*4);}
  }
  if(o.observer)o.observer({r.final_cost,r.predicted,r.linear_residual,r.linear_target,accepted,linear.iterations,&h,&linear.step,used_damping,r.linear_reason},o.context);
  if(accepted){linear.step.clear();linear.step.shrink_to_fit();h=Csr{};h=linearize(g,p);gradient();}
 }
 if(r.status.empty())r.status="iteration_limit";
 r.pattern_builds=cache.builds;r.pattern_hits=cache.hits;r.sparse_multiplies=work.multiplies-start.multiplies;r.sparse_nonzeros=work.nonzeros-start.nonzeros;return r;
}
}
