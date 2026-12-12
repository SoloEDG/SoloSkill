#include "nnls/solver.hpp"
#include <cmath>
#include <algorithm>
#include <stdexcept>
namespace nnls {
static double dot(const std::vector<double>& a,const std::vector<double>& b){long double s=0;for(std::size_t i=0;i<a.size();++i)s+=(long double)a[i]*b[i];return double(s);}
LinearResult solve_linear(const Csr& a,double damping,double tol,int limit){if(!std::isfinite(damping)||damping<=0||!std::isfinite(tol)||tol<=0)throw std::invalid_argument("linear options");LinearResult out;out.step.assign(a.n,0);auto r=a.gradient;for(auto&v:r)v=-v;auto z=r;for(int i=0;i<a.n;++i)z[i]/=a.diagonal(i)+damping;auto p=z;double rz=dot(r,z),norm=std::sqrt(dot(r,r));limit=limit>0?limit:10*a.n+50;
if(norm==0){out.converged=true;out.reason="zero_rhs";return out;}
for(int it=0;it<limit;++it){auto ap=a.multiply(p,damping);double denom=dot(p,ap);if(!std::isfinite(denom)||denom<=0){out.reason="nonpositive_curvature";break;}double alpha=rz/denom;for(int i=0;i<a.n;++i){out.step[i]+=alpha*p[i];r[i]-=alpha*ap[i];}out.iterations=it+1;auto actual=a.multiply(out.step,damping);for(int i=0;i<a.n;++i)actual[i]+=a.gradient[i];out.residual=std::sqrt(dot(actual,actual));if(out.residual<=tol*norm){out.converged=true;out.reason="residual";break;}for(int i=0;i<a.n;++i)z[i]=r[i]/(a.diagonal(i)+damping);double next=dot(r,z);if(!std::isfinite(next)||rz==0){out.reason="breakdown";break;}double beta=next/rz;for(int i=0;i<a.n;++i)p[i]=z[i]+beta*p[i];rz=next;}
if(out.reason.empty())out.reason="iteration_limit";return out;}
}
