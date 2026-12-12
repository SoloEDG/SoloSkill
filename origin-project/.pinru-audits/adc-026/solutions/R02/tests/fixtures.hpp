#pragma once
#include "nnls/solver.hpp"
#include <cmath>
#include <algorithm>
using namespace nnls;
Graph fixture(int groups,bool scaled,bool narrow,double prior){
 Graph g;g.add_variable(0,.1);Id rid=1;
 for(int k=0;k<groups;++k){Id a=2*k+1,b=a+1;double scale=scaled&&k%2==0?1e6:1;
 g.add_variable(a,1.5*scale);g.add_variable(b,-.3);
 for(int j=0;j<32;++j){double t=narrow?.5+1e-4*(-1.+2.*j/31):(-1.+2.*j/31);
 g.add_factor({rid++,Kind::Exp,{a,b,0},t,2*scale*std::exp(-.7*t)+.3,1});}
 if(k)g.add_factor({rid++,Kind::Difference,{a,a-2},0,2*scale-2*(scaled&&(k-1)%2==0?1e6:1),.01});
 }g.add_factor({rid,Kind::Prior,{0},0,.3,prior});return g;
}
// Independent long-double residual and analytic gradient, without evaluate/linearize.
std::pair<double,double> evidence(const Graph& g){
 std::map<Id,long double> grad;long double objective=0;
 for(const auto& [id,f]:g.factors()){
 (void)id;auto x=[&](int i){return (long double)g.variables().at(f.variables[i]);};
 long double r;std::map<Id,long double> j;
 if(f.kind==Kind::Exp){auto e=std::exp(x(1)*f.t);r=x(0)*e+x(2)-f.y;j[f.variables[0]]+=e;j[f.variables[1]]+=x(0)*f.t*e;j[f.variables[2]]+=1;}
 else if(f.kind==Kind::Difference){r=x(0)-x(1)-f.y;j[f.variables[0]]+=1;j[f.variables[1]]-=1;}
 else{r=x(0)-f.y;j[f.variables[0]]=1;}
 objective+=.5L*f.weight*r*r;for(auto [v,d]:j)grad[v]+=f.weight*d*r;
 }long double inf=0;for(auto [id,v]:grad){(void)id;inf=std::max(inf,std::abs(v));}return {double(objective),double(inf)};
}
