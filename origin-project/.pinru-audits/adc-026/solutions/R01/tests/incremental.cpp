#include "nnls/solver.hpp"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <new>
#include <random>
#include <string>

// Same active C++ payload accounting as the frozen native benchmark. All cache,
// discovery, candidate, edit and solver allocations are inside the interval.
struct alignas(std::max_align_t) Header{std::size_t bytes;};
static std::size_t live=0,peak=0;
void* operator new(std::size_t n){auto* p=static_cast<Header*>(std::malloc(sizeof(Header)+n));if(!p)throw std::bad_alloc();p->bytes=n;live+=n;peak=std::max(peak,live);return p+1;}
void operator delete(void* p)noexcept{if(p){auto* h=static_cast<Header*>(p)-1;live-=h->bytes;std::free(h);}}
void operator delete(void* p,std::size_t)noexcept{::operator delete(p);}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete[](void* p)noexcept{::operator delete(p);}
void operator delete[](void* p,std::size_t)noexcept{::operator delete(p);}
using namespace nnls;
static void require(bool b,const char* message){if(!b)throw std::runtime_error(message);}
static double relative(const std::vector<double>& a,const std::vector<double>& b){
 long double err=0,norm=0;require(a.size()==b.size(),"vector shape");
 for(std::size_t i=0;i<a.size();++i){err+=(long double)(a[i]-b[i])*(a[i]-b[i]);norm+=(long double)b[i]*b[i];}
 return norm==0?(err==0?0:INFINITY):double(std::sqrt(err/norm));
}
struct Reference {
 StructureCache cache;Csr h;double c=0;
 const Csr& update(const Graph& g){h=Csr{};const auto& p=cache.get(g);h=linearize(g,p);return h;}
 const Pattern& pattern(const Graph& g){return cache.get(g);}
};
static Trial trial(const Graph& g,IncrementalCache& c,const std::vector<double>& d){return assess(g,c,d);}
static Trial trial(const Graph& g,Reference& c,const std::vector<double>& d){auto t=assess(g,c.pattern(g),c.h,d);c.c=t.accepted?t.new_cost:t.old_cost;return t;}
static const Csr& system(IncrementalCache& c){return c.system();}
static const Csr& system(Reference& c){return c.h;}
static double current(IncrementalCache& c){return c.current_cost();}
static void publish(Graph& g,const Trial& t){if(t.accepted)for(auto [id,x]:t.values)g.set_variable(id,x);}

// The same LM loop and unchanged defaults on both sides. The mandatory first
// attempt is executed separately; continuation retains its damping state.
struct Counts{int accepted=0,rejected=0,linear=0;};
template<class Cache> static bool attempt(Graph& g,Cache& c,double& lambda,Counts& counts,bool prepared=false){
 const auto& h=prepared?system(c):c.update(g);auto l=solve_linear(h,lambda);counts.linear+=l.iterations;
 if(!l.converged){lambda=std::min(1e12,lambda*10);++counts.rejected;return false;}
 auto t=trial(g,c,l.step);publish(g,t);
 if(t.accepted){++counts.accepted;lambda=std::max(1e-14,lambda*(t.ratio>.75?.3:1.));}
 else{++counts.rejected;lambda=std::min(1e12,lambda*4);}
 return t.accepted;
}
template<class Cache> static double finish(Graph& g,Cache& c,double lambda,Counts& counts){
 for(int iter=1;iter<100;++iter){const auto& h=c.update(g);double inf=0;for(double x:h.gradient)inf=std::max(inf,std::abs(x));
  if(inf<=1e-9)return inf;
  attempt(g,c,lambda,counts,true);
 }
 throw std::runtime_error("original outer iteration limit");
}

// Generate online, starting afresh with seed 26 for every complete sequence.
// Each transaction touches only one group's observations/parameters. Added
// observations have the original model's truth; shared offset and links remain.
struct Edits {
 std::mt19937 rng{26};
 void apply(Graph& g,int iteration){
  unsigned group=rng()%128,point=rng()%32;Id a=2*group+1,b=a+1;
  Id observation=group==0?point+1:33*group+point;
  switch(iteration%4){
   case 0:{double t=-1.+2.*(rng()%1001)/1000.;g.add_factor({100000+Id(iteration),Kind::Exp,{a,b,0},t,2*std::exp(-.7*t)+.3,.25+double(rng()%200)/100.});break;}
   case 1:{if(g.factors().count(observation))g.remove_factor(observation);else {auto it=g.factors().lower_bound(group?33*group:1);g.remove_factor(it->first);}break;}
   case 2:{if(g.factors().count(observation))g.set_weight(observation,.25+double(rng()%300)/100.);else {auto it=g.factors().lower_bound(group?33*group:1);g.set_weight(it->first,.75);}break;}
   case 3:g.set_variable(a,g.variables().at(a)+.01*(int(rng()%7)-3));g.set_variable(b,g.variables().at(b)+.003*(int(rng()%5)-2));break;
  }
 }
};
struct Errors{double cost=0,gradient=0,op=0,candidate=0,parameters=0,linear=0;std::size_t rows=0;};
static Errors errors;
static void compare(Graph& g,IncrementalCache& c,bool bad=false,double damping=.001){
 const auto& h=c.update(g);auto p=analyze(g);auto full=linearize(g,p);
 double ce=std::abs(c.current_cost()-cost(g,g.variables()));
 double ge=relative(h.gradient,full.gradient),oe=0;
 // Check every operator column, not merely a random projection.
 for(int i=0;i<h.n;++i){std::vector<double> basis(h.n);basis[i]=1;oe=std::max(oe,relative(h.multiply(basis),full.multiply(basis)));}
 errors.cost=std::max(errors.cost,ce);errors.gradient=std::max(errors.gradient,ge);errors.op=std::max(errors.op,oe);
 require(ce<=1e-9,"current cost mismatch");require(ge<=1e-10,"gradient mismatch");require(oe<=1e-10,"operator mismatch");
 auto l=solve_linear(h,damping),lf=solve_linear(full,damping);
 require(l.converged&&lf.converged,"linear convergence");
 for(int k=0;k<2;++k){const auto& matrix=k?full:h;const auto& step=k?lf.step:l.step;
  auto actual=matrix.multiply(step,damping);std::vector<double> rhs=matrix.gradient;for(auto& v:rhs)v=-v;
  double error=relative(actual,rhs);errors.linear=std::max(errors.linear,error);require(error<=1e-10,"true relative linear residual");
 }
 auto d=bad?std::vector<double>(h.n,1000):l.step;
 auto t=assess(g,c,d),ref=assess(g,p,full,d);
 require(t.accepted==ref.accepted,"same candidate acceptance mismatch");
 if(std::isfinite(t.new_cost)){double e=std::abs(t.new_cost-ref.new_cost);errors.candidate=std::max(errors.candidate,e);require(e<=1e-9,"candidate cost mismatch");}
 if(!bad){auto independent=assess(g,p,full,lf.step);
  require(t.accepted==independent.accepted,"independent candidate decision mismatch");
  require(std::abs(t.new_cost-independent.new_cost)<=1e-9,"independent candidate cost mismatch");
 }
 if(bad)require(!t.accepted,"bad candidate accepted");
}
static void edge_cases(){
 Graph g;g.add_variable(7,2);g.add_variable(9,-1);g.add_variable(11,4);
 g.add_factor({1,Kind::Difference,{7,7},0,3,2});g.add_factor({2,Kind::Prior,{9},0,.25,1});
 IncrementalCache c;compare(g,c);auto n=c.evaluations;c.update(g);require(c.evaluations==n,"unchanged point reevaluated");
 g.set_variable(11,9);c.update(g);require(c.evaluations==n,"unconstrained parameter reevaluated rows");
 g.set_weight(2,3);compare(g,c);require(c.evaluations==n+1,"weight edit scope");
 g.remove_factor(2);compare(g,c);require(c.system().gradient[1]==0,"unconstrained gradient");
 auto l=solve_linear(c.system(),.001);require(l.step[1]==0&&l.step[2]==0,"unconstrained deterministic step");
 g.remove_factor(1);compare(g,c);require(c.current_cost()==0,"empty objective");
 g.add_factor({2,Kind::Prior,{7},0,3,1});compare(g,c);compare(g,c,true);
 g.set_weight(2,2);compare(g,c);auto step=solve_linear(c.system(),.001);publish(g,assess(g,c,step.step));
 g.set_weight(2,4);compare(g,c); // edit after accepted step before sync
 for(int i=0;i<1000;++i){g.remove_factor(2);g.add_factor({2,Kind::Prior,{7},0,3+double(i%3),double(i%5)+1});c.update(g);}
 compare(g,c);Graph replacement;replacement.add_variable(7,5);replacement.add_variable(9,1);replacement.add_variable(11,2);replacement.add_factor({2,Kind::Prior,{9},0,7,3});g=replacement;compare(g,c);
 g.add_variable(100,5);compare(g,c);g.set_variable(9,2);compare(g,c);
 // Same cache, different owner; invalid evaluation then recovery.
 auto other=regression(1);compare(other,c);other.set_variable(2,1000);bool threw=false;try{c.update(other);}catch(const std::domain_error&){threw=true;}require(threw,"nonfinite update accepted");other.set_variable(2,-.3);compare(other,c);
 // Copy/move/replacement, including the moved-from source at its old address.
 auto moving=regression(2);IncrementalCache moving_cache;compare(moving,moving_cache);
 Graph moved(std::move(moving));compare(moving,moving_cache);compare(moved,moving_cache);
 Graph copied=moved;compare(copied,moving_cache);copied.set_weight(1,2);compare(copied,moving_cache);compare(moved,moving_cache);
 moved=std::move(copied);compare(copied,moving_cache);compare(moved,moving_cache);
 moving_cache.clear();compare(moved,moving_cache);
 StructureCache structure;structure.get(moved);Graph different;different.add_variable(1234,2);different.add_factor({1,Kind::Prior,{1234},0,1,1});moved=different;
 require(structure.get(moved).columns==analyze(moved).columns,"structure cache replacement");
 moved=regression(2);compare(moved,moving_cache);
 // A definition changes while identity and sparsity remain the same; include
 // nonzero irreducible residuals and an aliased exponential derivative.
 moved.remove_factor(1);moved.add_factor({1,Kind::Exp,{1,2,0},.73,1.37,2.4});compare(moved,moving_cache);
 moved.add_factor({99999,Kind::Exp,{1,1,0},.2,3.7,.4});compare(moved,moving_cache);
 auto stale_step=solve_linear(moving_cache.system(),.001).step;
 moved.set_weight(1,.7);auto safe=assess(moved,moving_cache,stale_step);auto p=analyze(moved);auto full=linearize(moved,p);auto expected=assess(moved,p,full,stale_step);
 require(safe.old_cost==expected.old_cost&&safe.new_cost==expected.new_cost&&safe.accepted==expected.accepted,"assessment must synchronize cache");
 auto small=regression(3);IncrementalCache ic;auto report=optimize(small,ic);require(report.status=="converged"&&report.gradient_inf<=1e-9,"incremental public optimize");
 Options o;o.max_iterations=0;require(optimize(small,ic,o).status=="iteration_limit","incremental iteration limit");
}
template<class T> static void array(std::ostream& out,const T& values){out<<'[';bool first=true;for(auto v:values){if(!first)out<<',';first=false;out<<v;}out<<']';}
static void state(std::ostream& out,const Csr& h){out<<"{\"gradient\":";array(out,h.gradient);out<<",\"offsets\":";array(out,h.offsets);out<<",\"columns\":";array(out,h.columns);out<<",\"values\":";array(out,h.values);out<<'}';}
static Report converge(Graph& g,IncrementalCache& c,double damping){Options o;o.initial_damping=damping;return optimize(g,c,o);}
static Report converge(Graph& g,Reference& c,double damping){Options o;o.initial_damping=damping;c.h=Csr{};auto r=optimize(g,c.cache,o);c.c=r.final_cost;return r;}
static void correctness(bool solve_each){
 errors=Errors{};edge_cases();auto g=regression(128,32),reference=g;IncrementalCache c;Reference ref;Edits edits,ref_edits;Counts ci,cr;
 std::ofstream states(solve_each?"build/converged_edit_states.jsonl":"build/edit_states.jsonl");states<<std::setprecision(17);
 std::ofstream trace(solve_each?"build/converged_edit_trace.csv":"build/edit_trace.csv");trace<<std::setprecision(17)<<"edit,cost,reference_cost,gradient_relative,operator_relative,candidate_accepted,reference_accepted,final_cost,reference_final_cost,parameter_relative,gradient_inf,reference_gradient_inf,evaluated_rows\n";
 double lambda=.001,lambda_ref=.001;
 for(int i=0;i<200;++i){
  if(solve_each){lambda=.001;lambda_ref=.001;}
  edits.apply(g,i);ref_edits.apply(reference,i);auto before=c.evaluations;compare(g,c,false,lambda);auto evaluated=c.evaluations-before;
  if(solve_each&&i>0&&i%4!=3){require(evaluated<=1,"local factor edit reevaluated graph");}
  if(solve_each&&i%4==3)require(evaluated<=36,"local parameter edit reevaluated graph");
  double initial=current(c);ref.update(reference);double initial_ref=cost(reference,reference.variables());
  states<<"{\"edit\":"<<i<<",\"cost\":"<<initial<<",\"reference_cost\":"<<initial_ref<<",\"variable_ids\":";array(states,c.columns());
  states<<",\"system\":";state(states,c.system());states<<",\"reference_system\":";state(states,ref.h);
  auto lt=solve_linear(c.system(),lambda),rt=solve_linear(ref.h,lambda_ref);auto ct=trial(g,c,lt.step),ft=trial(reference,ref,rt.step);
  states<<",\"candidate_cost\":"<<ct.new_cost<<",\"reference_candidate_cost\":"<<ft.new_cost<<",\"predicted\":"<<ct.predicted<<",\"reference_predicted\":"<<ft.predicted;
  bool accepted=attempt(g,c,lambda,ci),accepted_ref=attempt(reference,ref,lambda_ref,cr);
  require(accepted==accepted_ref,"sequence candidate acceptance mismatch");
  double gi=solve_each?finish(g,c,lambda,ci):-1,gr=solve_each?finish(reference,ref,lambda_ref,cr):-1;
  std::vector<double> x,y;for(auto [id,v]:g.variables()){x.push_back(v);y.push_back(reference.variables().at(id));}
  require(ci.accepted==cr.accepted&&ci.rejected==cr.rejected&&ci.linear==cr.linear,"continuation decisions mismatch");
  states<<",\"accepted\":"<<accepted<<",\"reference_accepted\":"<<accepted_ref<<",\"final_parameters\":";array(states,x);states<<",\"reference_final_parameters\":";array(states,y);states<<"}\n";
  double pe=relative(x,y);errors.parameters=std::max(errors.parameters,pe);
  require(pe<=1e-10,"final parameter mismatch");double fc=cost(g,g.variables()),fr=cost(reference,reference.variables());require(std::abs(fc-fr)<=1e-9,"final true cost mismatch");
  trace<<i<<','<<initial<<','<<initial_ref<<','<<errors.gradient<<','<<errors.op<<','<<accepted<<','<<accepted_ref<<','<<fc<<','<<fr<<','<<pe<<','<<gi<<','<<gr<<','<<evaluated<<'\n';
  errors.rows+=evaluated;
 }
 auto final=converge(g,c,solve_each?.001:lambda),final_ref=converge(reference,ref,solve_each?.001:lambda_ref);
 require(final.status=="converged"&&final_ref.status=="converged","final convergence");
 require(final.gradient_inf<=1e-9&&final_ref.gradient_inf<=1e-9,"original final gradient tolerance");
 require(std::abs(final.final_cost-final_ref.final_cost)<=1e-9,"final objective mismatch");
 require(g.variables()==reference.variables(),"final parameter identity");
 std::ofstream parameters(solve_each?"build/converged_final_parameters.csv":"build/final_parameters.csv");parameters<<std::setprecision(17)<<"id,incremental,reference\n";for(auto [id,x]:g.variables())parameters<<id<<','<<x<<','<<reference.variables().at(id)<<'\n';
 std::cout<<std::setprecision(17)<<"correctness solve_each="<<solve_each<<" edits=200 final_cost="<<final.final_cost<<" final_gradient_inf="<<final.gradient_inf<<" max_cost_abs="<<errors.cost<<" max_gradient_relative="<<errors.gradient<<" max_operator_relative="<<errors.op<<" max_candidate_cost_abs="<<errors.candidate<<" max_final_parameter_relative="<<errors.parameters<<" max_true_linear_relative="<<errors.linear<<" edit_rows="<<errors.rows<<" accepted="<<ci.accepted<<" reference_accepted="<<cr.accepted<<" rejected="<<ci.rejected<<" reference_rejected="<<cr.rejected<<'\n';
}
struct Measurement{double seconds,graph_seconds,edit_seconds,final_cost,gradient_inf;std::size_t bytes;Counts counts;};
template<class Cache> static Measurement run(bool solve_each){
 auto graph_start=std::chrono::steady_clock::now();auto g=regression(128,32);double graph_seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-graph_start).count();Edits edits;auto base=live;peak=base;
 auto start=std::chrono::steady_clock::now();Cache c;Counts counts;double editing=0,lambda=.001;
 for(int i=0;i<200;++i){auto t=std::chrono::steady_clock::now();edits.apply(g,i);editing+=std::chrono::duration<double>(std::chrono::steady_clock::now()-t).count();if(solve_each)lambda=.001;attempt(g,c,lambda,counts);if(solve_each)finish(g,c,lambda,counts);}
 auto final=converge(g,c,solve_each?.001:lambda);counts.accepted+=final.accepted;counts.rejected+=final.rejected;counts.linear+=final.linear_iterations;require(final.status=="converged"&&final.gradient_inf<=1e-9,"benchmark final convergence");
 auto stop=std::chrono::steady_clock::now();auto bytes=peak-base;
 return {std::chrono::duration<double>(stop-start).count(),graph_seconds,editing,final.final_cost,final.gradient_inf,bytes,counts};
}
static void benchmark(bool solve_each){
 run<IncrementalCache>(solve_each);run<Reference>(solve_each);std::vector<double> inc,full;std::size_t im=0,fm=0;
 std::cout<<std::setprecision(17)<<"protocol: solve_each="<<solve_each<<" groups=128 points=32 seed=26 edits=200 warmup=1 repeats=5; complete edit+discovery+cache+true candidate+convergence; active C++ payload excludes initial graph\n";
 for(int i=0;i<5;++i){Measurement a,b;if(i%2){b=run<Reference>(solve_each);a=run<IncrementalCache>(solve_each);}else{a=run<IncrementalCache>(solve_each);b=run<Reference>(solve_each);}
  inc.push_back(a.seconds);full.push_back(b.seconds);im=std::max(im,a.bytes);fm=std::max(fm,b.bytes);
  for(int k=0;k<2;++k){const auto& m=k?b:a;std::cout<<(k?"full":"incremental")<<" round="<<i<<" total_seconds="<<m.seconds<<" graph_seconds="<<m.graph_seconds<<" edit_seconds="<<m.edit_seconds<<" solve_seconds="<<m.seconds-m.edit_seconds<<" peak_extra_bytes="<<m.bytes<<" final_cost="<<m.final_cost<<" final_gradient_inf="<<m.gradient_inf<<" accepted="<<m.counts.accepted<<" rejected="<<m.counts.rejected<<" linear_iterations="<<m.counts.linear<<'\n';}
  require(a.final_cost==b.final_cost&&a.gradient_inf==b.gradient_inf&&a.counts.accepted==b.counts.accepted&&a.counts.rejected==b.counts.rejected&&a.counts.linear==b.counts.linear,"benchmark numerical agreement");
  require(a.bytes<=b.bytes,"incremental peak exceeds full rebuild");
 }
 std::sort(inc.begin(),inc.end());std::sort(full.begin(),full.end());std::cout<<"median incremental="<<inc[2]<<" full="<<full[2]<<" ratio="<<inc[2]/full[2]<<" peak_incremental="<<im<<" peak_full="<<fm<<'\n';
 require(inc[2]<=full[2],"incremental median exceeds full rebuild");
}
int main(int argc,char** argv){try{if(argc>1&&std::string(argv[1])=="--bench") {benchmark(false);benchmark(true);}else {correctness(false);correctness(true);}}catch(const std::exception& e){std::cerr<<"FAIL: "<<e.what()<<'\n';return 1;}}
