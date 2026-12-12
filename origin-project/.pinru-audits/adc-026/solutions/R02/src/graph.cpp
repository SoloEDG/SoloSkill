#include "nnls/solver.hpp"
#include <cmath>
#include <stdexcept>
namespace nnls {
void Graph::add_variable(Id id,double x){if(!std::isfinite(x)||variables_.count(id))throw std::invalid_argument("variable identity/value");variables_[id]=x;++structure_;++numeric_;}
void Graph::set_variable(Id id,double x){if(!std::isfinite(x)||!variables_.count(id))throw std::invalid_argument("variable update");variables_.at(id)=x;++numeric_;}
void Graph::add_factor(Factor f){int n=f.kind==Kind::Exp?3:(f.kind==Kind::Difference?2:1);if(factors_.count(f.id)||int(f.variables.size())!=n||!std::isfinite(f.t)||!std::isfinite(f.y)||!std::isfinite(f.weight)||f.weight<=0)throw std::invalid_argument("factor identity/shape/value");for(auto id:f.variables)if(!variables_.count(id))throw std::invalid_argument("dangling variable");factors_.emplace(f.id,std::move(f));++structure_;++numeric_;}
void Graph::remove_factor(Id id){if(!factors_.erase(id))throw std::invalid_argument("unknown factor");++structure_;++numeric_;}
void Graph::set_weight(Id id,double w){if(!std::isfinite(w)||w<=0)throw std::invalid_argument("weight");factors_.at(id).weight=w;++numeric_;}
Graph regression(int groups,int points){if(groups<1||points<3)throw std::invalid_argument("fixture dimensions");Graph g;g.add_variable(0,.1);Id rid=1;for(int k=0;k<groups;++k){Id a=2*k+1,b=a+1;g.add_variable(a,1.5);g.add_variable(b,-.3);for(int j=0;j<points;++j){double t=-1.+2.*j/(points-1);g.add_factor({rid++,Kind::Exp,{a,b,0},t,2*std::exp(-.7*t)+.3,1});}if(k)g.add_factor({rid++,Kind::Difference,{a,a-2},0,0,.01});}g.add_factor({rid,Kind::Prior,{0},0,.3,1});return g;}
}
