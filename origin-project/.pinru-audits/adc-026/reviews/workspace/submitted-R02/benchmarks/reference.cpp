#include "nnls/solver.hpp"
#include <cmath>
#include <algorithm>
#include <stdexcept>
namespace nnls {
static double dot(const std::vector<double>& a,const std::vector<double>& b){long double s=0;for(std::size_t i=0;i<a.size();++i)s+=(long double)a[i]*b[i];return double(s);}
LinearResult strict_solve_linear(const Csr& a,double damping,double tol,int limit){if(!std::isfinite(damping)||damping<=0||!std::isfinite(tol)||tol<=0)throw std::invalid_argument("linear options");LinearResult out;out.step.assign(a.n,0);auto r=a.gradient;for(auto&v:r)v=-v;auto z=r;for(int i=0;i<a.n;++i)z[i]/=a.diagonal(i)+damping;auto p=z;double rz=dot(r,z),norm=std::sqrt(dot(r,r));out.rhs_norm=norm;out.target=tol*norm;limit=limit>0?limit:10*a.n+50;
if(norm==0){out.converged=true;out.reason="zero_rhs";return out;}
for(int it=0;it<limit;++it){auto ap=a.multiply(p,damping);double denom=dot(p,ap);if(!std::isfinite(denom)||denom<=0){out.reason="nonpositive_curvature";break;}double alpha=rz/denom;for(int i=0;i<a.n;++i){out.step[i]+=alpha*p[i];r[i]-=alpha*ap[i];}out.iterations=it+1;auto actual=a.multiply(out.step,damping);for(int i=0;i<a.n;++i)actual[i]+=a.gradient[i];out.residual=std::sqrt(dot(actual,actual));if(out.residual<=tol*norm){out.converged=true;out.reason="residual";break;}for(int i=0;i<a.n;++i)z[i]=r[i]/(a.diagonal(i)+damping);double next=dot(r,z);if(!std::isfinite(next)||rz==0){out.reason="breakdown";break;}double beta=next/rz;for(int i=0;i<a.n;++i)p[i]=z[i]+beta*p[i];rz=next;}
if(out.reason.empty())out.reason="iteration_limit";return out;}
}
#include "nnls/solver.hpp"
#include <cmath>
#include <algorithm>
namespace nnls {
Trial strict_assess(const Graph& g,const Pattern& p,const Csr& h,const std::vector<double>& d){Trial t;t.values=g.variables();t.old_cost=cost(g,g.variables());auto hd=h.multiply(d);long double prediction=0;for(int i=0;i<h.n;++i){prediction-=(long double)h.gradient[i]*d[i]+.5L*d[i]*hd[i];t.values.at(p.columns[i])+=d[i];}t.predicted=double(prediction);
try{t.new_cost=cost(g,t.values);}catch(...){t.new_cost=INFINITY;}
if(t.predicted>0&&std::isfinite(t.new_cost)){t.ratio=(t.old_cost-t.new_cost)/t.predicted;t.accepted=t.new_cost<t.old_cost&&t.ratio>1e-4;}return t;}
Report strict_optimize(Graph& g,StructureCache& cache,Options o){if(o.max_iterations<0||!std::isfinite(o.gradient_tolerance)||o.gradient_tolerance<=0)throw std::invalid_argument("nonlinear options");Report r;r.initial_cost=cost(g,g.variables());r.final_cost=r.initial_cost;double lambda=o.initial_damping;
for(int iter=0;iter<o.max_iterations;++iter){const auto& p=cache.get(g);auto h=linearize(g,p);r.gradient_inf=0;for(auto v:h.gradient)r.gradient_inf=std::max(r.gradient_inf,std::abs(v));if(r.gradient_inf<=o.gradient_tolerance){r.status="converged";break;}auto linear=strict_solve_linear(h,lambda,o.linear_tolerance,0);r.linear_iterations+=linear.iterations;r.linear_residual=linear.residual;r.linear_target=linear.target;r.linear_reason=linear.converged?"residual":(linear.reason=="iteration_limit"?"iteration_limit":(linear.reason=="breakdown"?"breakdown":"nonpositive_curvature"));
if(!linear.converged){lambda=std::min(1e12,lambda*10);++r.rejected;continue;}auto trial=strict_assess(g,p,h,linear.step);r.predicted=trial.predicted;if(trial.accepted){for(auto [id,v]:trial.values)g.set_variable(id,v);r.final_cost=trial.new_cost;++r.accepted;lambda=std::max(1e-14,lambda*(trial.ratio>.75?.3:1.));}else{++r.rejected;lambda=std::min(1e12,lambda*4);}}
if(r.status.empty())r.status="iteration_limit";r.pattern_builds=cache.builds;r.pattern_hits=cache.hits;return r;}
}
