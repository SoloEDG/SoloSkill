#include "fixtures.hpp"
#include <iostream>
#include <stdexcept>
#include <limits>
#include <fstream>
#include <iomanip>
void require(bool v,const char* msg){if(!v)throw std::runtime_error(msg);}
double independent_cost(const Graph& g){
 long double sum=0;for(const auto& [id,f]:g.factors()){
 (void)id;auto x=[&](int i){return g.variables().at(f.variables[i]);};double residual;
 if(f.kind==Kind::Exp)residual=std::sqrt(f.weight)*(x(0)*std::exp(x(1)*f.t)+x(2)-f.y);
 else if(f.kind==Kind::Difference)residual=std::sqrt(f.weight)*(x(0)-x(1)-f.y);
 else residual=std::sqrt(f.weight)*(x(0)-f.y);
 sum+=.5L*residual*residual;
 }return double(sum);
}
struct Audit {Graph old;std::ostream* trace=nullptr;std::size_t trials=0,accepted=0,failed=0;};
void inspect(const Evidence& e,void* context){
 auto& a=*static_cast<Audit*>(context);++a.trials;const auto& h=*e.system;const auto& d=*e.step;
 long double squared=0,prediction=0;double rhs=0;
 for(int i=0;i<h.n;++i){double v=e.damping*d[i],hd=0;for(int k=h.offsets[i];k<h.offsets[i+1];++k){v+=h.values[k]*d[h.columns[k]];hd+=h.values[k]*d[h.columns[k]];}
 v+=h.gradient[i];squared+=(long double)v*v;prediction-=(long double)h.gradient[i]*d[i]+.5L*d[i]*hd;rhs=std::max(rhs,std::abs(h.gradient[i]));}
 double norm=std::sqrt(double(squared));
 require(norm==e.linear_residual || (std::isnan(norm)&&std::isnan(e.linear_residual)),"reported true residual");
 auto candidate=a.old;auto it=candidate.variables().begin();
 bool finite=true;for(double v:d){double x=it->second+v;if(!std::isfinite(x)){finite=false;break;}auto id=it->first;++it;candidate.set_variable(id,x);}
 bool linear_ok=std::isfinite(norm)&&norm<=e.linear_target;
 if(e.accepted){++a.accepted;require(linear_ok,"uncertified acceptance");require(double(prediction)==e.predicted,"prediction");require(finite,"finite candidate");
 double oldcost=independent_cost(a.old),newcost=independent_cost(candidate);
 require(newcost<oldcost&&e.predicted>0&&(oldcost-newcost)/e.predicted>1e-4,"acceptance rule");
 require(newcost==e.cost,"published cost");a.old=std::move(candidate);
 }else if(!linear_ok)++a.failed;
 if(a.trace)*a.trace<<a.trials<<','<<e.cost<<','<<e.predicted<<','<<e.linear_residual<<','<<e.linear_target<<','<<e.linear_iterations<<','<<e.linear_reason<<','<<e.accepted<<'\n';
 (void)rhs;
}
int main(int argc,char** argv){std::ofstream trace;if(argc>1){trace.open(argv[1]);require(bool(trace),"open trace");trace<<std::setprecision(17);trace<<"trial,cost,predicted,true_residual,target,linear_iterations,linear_reason,accepted\n";}std::size_t trials=0,accepted=0,failed=0;int converged=0,limited=0;
 for(int groups:{32,128})for(bool scaled:{false,true})for(bool narrow:{false,true})for(double prior:{1.,1e-4,1e-8,1e-12}){
 auto g=fixture(groups,scaled,narrow,prior);Audit a{g,argc>1?&trace:nullptr};if(argc>1)trace<<"# groups="<<groups<<" scaled="<<scaled<<" narrow="<<narrow<<" prior="<<prior<<'\n';StructureCache cache;Options o;o.observer=inspect;o.context=&a;
 auto r=optimize(g,cache,o);auto [c,grad]=evidence(g);require(g.variables()==a.old.variables(),"atomic publication");
 require(std::isfinite(c),"final objective");if(r.status=="converged"){++converged;require(grad<=1e-9,"independent final gradient");}else{++limited;require(r.status=="iteration_limit","stop reason");}
 auto h=linearize(g,cache.get(g));double inf=0;for(double v:h.gradient)inf=std::max(inf,std::abs(v));require(inf==r.gradient_inf,"final gradient evidence");
 trials+=a.trials;accepted+=a.accepted;failed+=a.failed;
 }
 auto g=regression(32);auto old=g.variables();StructureCache cache;Options o;o.max_iterations=1;o.max_linear_iterations=1;auto r=optimize(g,cache,o);
 require(r.status=="iteration_limit"&&r.accepted==0&&g.variables()==old,"budget failure atomicity");
 o.max_iterations=0;r=optimize(g,cache,o);require(r.status=="iteration_limit"&&r.gradient_inf>1e-9,"zero budget evidence");
 o.initial_damping=std::numeric_limits<double>::quiet_NaN();bool threw=false;try{optimize(g,cache,o);}catch(const std::invalid_argument&){threw=true;}require(threw,"validate options before work");
 Csr h;h.n=2;h.offsets={0,1,2};h.columns={0,1};h.values={1e30,1e30};h.gradient={1,1};auto lr=solve_linear(h,1);require(lr.converged,"tiny certified linear step");
 Graph tiny;tiny.add_variable(1,0);tiny.add_factor({1,Kind::Prior,{1},0,1e-15,1e30});Options tiny_o;tiny_o.max_iterations=1;auto tr=optimize(tiny,cache,tiny_o);require(tr.status=="iteration_limit","tiny step is not convergence");
 std::cout<<"trials="<<trials<<" accepted="<<accepted<<" linear_failures="<<failed<<" converged="<<converged<<" iteration_limit="<<limited<<" invalid_accepts=0\n";
}
