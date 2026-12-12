#include "nnls/solver.hpp"
#include <algorithm>
#include <cmath>

namespace nnls {
void IncrementalCache::clear(){valid_=false;}

void IncrementalCache::invalidate_entries(const CachedRow& row){
 // Mark exactly the entries whose ordered sums changed. Re-summing those
 // entries from cached rows reproduces the full assembler's double arithmetic,
 // including cancellation near a zero gradient, without stale subtraction.
 for(int a=0;a<row.size;++a){
  int i=row.columns[a];gradient_dirty_[i]=1;
  for(int b=0;b<row.size;++b){
   int col=row.columns[b];
   auto begin=system_.columns.begin()+system_.offsets[i];
   auto end=system_.columns.begin()+system_.offsets[i+1];
   auto it=std::lower_bound(begin,end,col);
   auto slot=it-system_.columns.begin();
   if(it==end||*it!=col){
    system_.columns.insert(it,col);
    matrix_dirty_.insert(matrix_dirty_.begin()+slot,0);
    system_.values.insert(system_.values.begin()+slot,0);
    for(int k=i+1;k<=system_.n;++k)++system_.offsets[k];
   }
   matrix_dirty_[slot]=1;
  }
 }
}

const Csr& IncrementalCache::update(const Graph& g){
 // Graph numeric revisions are globally unique mutation stamps. Copies keep
 // the stamp only while their complete contents are identical.
 if(valid_&&version_==g.numeric_version()){++updates;return system_;}
 // Compare identities, not just graph address or version: copying/replacing a
 // Graph at the same address must never resurrect a previous numerical point.
 bool reset=!valid_||pattern_.columns.size()!=g.variables().size();
 if(!reset){std::size_t i=0;for(auto [id,x]:g.variables()){
  (void)x;if(pattern_.columns[i++]!=id){reset=true;break;}
 }}
 valid_=false;
 try{
  if(reset){
   pattern_=Pattern{};system_=Csr{};rows_.clear();matrix_dirty_.clear();
   pattern_.columns.reserve(g.variables().size());
   for(auto [id,x]:g.variables()){
    (void)x;pattern_.index.emplace(id,int(pattern_.columns.size()));pattern_.columns.push_back(id);
   }
   system_.n=int(pattern_.columns.size());system_.offsets.resize(system_.n+1);
   system_.gradient.assign(system_.n,0);gradient_dirty_.assign(system_.n,0);
   point_.resize(system_.n);changed_.assign(system_.n,1);
   rows_.reserve(g.factors().size()+256);
   for(int i=0;i<system_.n;++i){system_.offsets[i]=i;system_.columns.push_back(i);matrix_dirty_.push_back(0);system_.values.push_back(0);}
   system_.offsets[system_.n]=system_.n;
  }
  std::size_t k=0;bool all_changed=!point_.empty();
  for(auto [id,x]:g.variables()){
   (void)id;changed_[k]=reset||point_[k]!=x;all_changed=all_changed&&changed_[k];point_[k++]=x;
  }
  if(all_changed){std::fill(matrix_dirty_.begin(),matrix_dirty_.end(),1);std::fill(gradient_dirty_.begin(),gradient_dirty_.end(),1);}
  std::size_t r=0;
  for(const auto& [id,f]:g.factors()){
   while(r<rows_.size()&&rows_[r].id<id){if(!all_changed)invalidate_entries(rows_[r]);rows_.erase(rows_.begin()+r);}
   bool exists=r<rows_.size()&&rows_[r].id==id;
   bool dirty=!exists||all_changed||rows_[r].revision!=f.revision;
   if(exists&&!dirty)for(int a=0;a<rows_[r].size;++a)dirty=dirty||changed_[rows_[r].columns[a]];
   if(dirty){
    if(exists&&!all_changed)invalidate_entries(rows_[r]);
    auto row=evaluate(f,g.variables());CachedRow next;next.id=id;next.revision=f.revision;next.residual=row.residual;
    for(auto [var,j]:row.jacobian){next.columns[next.size]=pattern_.index.at(var);next.jacobian[next.size++]=j;}
    if(exists)rows_[r]=next;
    else{
     if(rows_.size()==rows_.capacity())rows_.reserve(rows_.size()+std::max<std::size_t>(256,rows_.size()/8));
     rows_.insert(rows_.begin()+r,next);
    }
    invalidate_entries(next);++evaluations;
   }else ++reused;
   ++r;
  }
  while(rows_.size()>r){if(!all_changed)invalidate_entries(rows_.back());rows_.pop_back();}
  long double total=0;
  for(const auto& row:rows_)total+=.5L*row.residual*row.residual;
  cost_=double(total);
  if(!std::isfinite(cost_))throw std::domain_error("nonfinite cost");
  for(std::size_t i=0;i<system_.values.size();++i)if(matrix_dirty_[i])system_.values[i]=0;
  for(int i=0;i<system_.n;++i)if(gradient_dirty_[i])system_.gradient[i]=0;
  for(const auto& row:rows_)for(int a=0;a<row.size;++a){
   int i=row.columns[a];
   if(!gradient_dirty_[i])continue;
   double j=row.jacobian[a];system_.gradient[i]+=j*row.residual;
   for(int b=0;b<row.size;++b){
    auto begin=system_.columns.begin()+system_.offsets[i];
    auto end=system_.columns.begin()+system_.offsets[i+1];
    auto slot=std::lower_bound(begin,end,row.columns[b])-system_.columns.begin();
    if(matrix_dirty_[slot])system_.values[slot]+=j*row.jacobian[b];
   }
  }
  for(auto x:system_.values)if(!std::isfinite(x))throw std::domain_error("nonfinite normal matrix");
  for(auto x:system_.gradient)if(!std::isfinite(x))throw std::domain_error("nonfinite gradient");
  std::fill(matrix_dirty_.begin(),matrix_dirty_.end(),0);std::fill(gradient_dirty_.begin(),gradient_dirty_.end(),0);
  version_=g.numeric_version();valid_=true;++updates;return system_;
 }catch(...){valid_=false;throw;}
}

Trial assess(const Graph& g,IncrementalCache& cache,const std::vector<double>& d){
 cache.update(g);const auto& columns=cache.columns();const auto& h=cache.system();
 Trial t;t.values=g.variables();t.old_cost=cache.current_cost();
 auto hd=h.multiply(d);long double prediction=0;
 for(int i=0;i<h.n;++i){prediction-=(long double)h.gradient[i]*d[i]+.5L*d[i]*hd[i];t.values.at(columns[i])+=d[i];}
 t.predicted=double(prediction);
 try{t.new_cost=cost(g,t.values);}catch(...){t.new_cost=INFINITY;}
 if(t.predicted>0&&std::isfinite(t.new_cost)){t.ratio=(t.old_cost-t.new_cost)/t.predicted;t.accepted=t.new_cost<t.old_cost&&t.ratio>1e-4;}
 return t;
}

Report optimize(Graph& g,IncrementalCache& cache,Options o){
 if(o.max_iterations<0||!std::isfinite(o.gradient_tolerance)||o.gradient_tolerance<=0)throw std::invalid_argument("nonlinear options");
 Report r;cache.update(g);r.initial_cost=cache.current_cost();r.final_cost=r.initial_cost;double lambda=o.initial_damping;
 for(int iter=0;iter<o.max_iterations;++iter){
  const auto& h=cache.update(g);r.gradient_inf=0;
  for(auto v:h.gradient)r.gradient_inf=std::max(r.gradient_inf,std::abs(v));
  if(r.gradient_inf<=o.gradient_tolerance){r.status="converged";break;}
  auto linear=solve_linear(h,lambda,o.linear_tolerance);r.linear_iterations+=linear.iterations;
  if(!linear.converged){lambda=std::min(1e12,lambda*10);++r.rejected;continue;}
  auto trial=assess(g,cache,linear.step);
  if(trial.accepted){for(auto [id,v]:trial.values)g.set_variable(id,v);r.final_cost=trial.new_cost;++r.accepted;lambda=std::max(1e-14,lambda*(trial.ratio>.75?.3:1.));}
  else{++r.rejected;lambda=std::min(1e12,lambda*4);}
 }
 if(r.status.empty())r.status="iteration_limit";
 return r;
}
}
