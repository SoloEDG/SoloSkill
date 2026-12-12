#include "nnls/solver.hpp"
#include <cmath>
#include <limits>
#include <stdexcept>
namespace nnls {
Row evaluate(const Factor& f,const std::map<Id,double>& x){Row row{};double s=std::sqrt(f.weight);auto v=[&](int i){return x.at(f.variables.at(i));};
if(f.kind==Kind::Exp){double e=std::exp(v(1)*f.t);row.residual=s*(v(0)*e+v(2)-f.y);row.jacobian[f.variables[0]]+=s*e;row.jacobian[f.variables[1]]+=s*v(0)*f.t*e;row.jacobian[f.variables[2]]+=s;}
else if(f.kind==Kind::Difference){row.residual=s*(v(0)-v(1)-f.y);row.jacobian[f.variables[0]]+=s;row.jacobian[f.variables[1]]-=s;}
else{row.residual=s*(v(0)-f.y);row.jacobian[f.variables[0]]=s;}
if(!std::isfinite(row.residual))throw std::domain_error("nonfinite residual");for(auto [id,j]:row.jacobian){(void)id;if(!std::isfinite(j))throw std::domain_error("nonfinite derivative");}return row;}
double cost(const Graph& g,const std::map<Id,double>& x){long double total=0;for(const auto& [id,f]:g.factors()){(void)id;auto r=evaluate(f,x).residual;total+=.5L*r*r;}double c=double(total);if(!std::isfinite(c))throw std::domain_error("nonfinite cost");return c;}
}
