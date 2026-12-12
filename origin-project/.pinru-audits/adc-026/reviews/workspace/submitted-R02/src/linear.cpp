#include "nnls/solver.hpp"
#include <cmath>
#include <algorithm>
namespace nnls {
static double dot(const std::vector<double>& a,const std::vector<double>& b){long double s=0;for(std::size_t i=0;i<a.size();++i)s+=(long double)a[i]*b[i];return double(s);}
LinearResult solve_linear(const Csr& a,double damping,double tol,int limit){
 if(!std::isfinite(damping)||damping<=0||!std::isfinite(tol)||tol<=0||limit<0)throw std::invalid_argument("linear options");
 LinearResult out;out.step.assign(a.n,0);auto r=a.gradient;for(auto&v:r)v=-v;
 std::vector<double> diagonal(a.n),ap(a.n);
 auto z=r;for(int i=0;i<a.n;++i){diagonal[i]=a.diagonal(i)+damping;z[i]/=diagonal[i];}auto p=z;
 double rz=dot(r,z);out.rhs_norm=std::sqrt(dot(r,r));out.target=tol*out.rhs_norm;out.residual=out.rhs_norm;
 limit=limit>0?limit:10*a.n+50;
 if(out.rhs_norm==0){out.converged=true;out.reason="zero_rhs";return out;}
 for(int it=0;it<limit;++it){
  a.multiply_into(p,ap,damping);double denom=dot(p,ap);
  if(!std::isfinite(denom)||denom<=0){out.reason="nonpositive_curvature";break;}
  double alpha=rz/denom;
  for(int i=0;i<a.n;++i){out.step[i]+=alpha*p[i];r[i]-=alpha*ap[i];}
  out.iterations=it+1;
  bool refresh=std::sqrt(dot(r,r))<=10*out.target || (it+1)%8==0 || it+1==limit;
  if(refresh){
   // Reuse the product buffer: certification needs no additional live vector.
   a.multiply_into(out.step,ap,damping);
   for(int i=0;i<a.n;++i)ap[i]+=a.gradient[i];
   out.residual=std::sqrt(dot(ap,ap));
   if(std::isfinite(out.residual)&&out.residual<=out.target){out.converged=true;out.reason="residual";return out;}
  }
  for(int i=0;i<a.n;++i)z[i]=r[i]/diagonal[i];
  double next=dot(r,z);
  if(!std::isfinite(next)||rz==0){out.reason="breakdown";break;}
  double beta=next/rz;
  for(int i=0;i<a.n;++i)p[i]=z[i]+beta*p[i];
  rz=next;
 }
 a.multiply_into(out.step,ap,damping);for(int i=0;i<a.n;++i)ap[i]+=a.gradient[i];
 out.residual=std::sqrt(dot(ap,ap));
 if(out.reason.empty())out.reason="iteration_limit";
 return out;
}
}
