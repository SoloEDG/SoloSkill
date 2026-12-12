#pragma once
#include "kernels.hpp"
#include "saved.hpp"
#include "accumulate.hpp"
#include <optional>
#include <unordered_map>
#include <limits>
#include <algorithm>
namespace ad {
using Id=size_t;
struct Node {
 Op op;std::vector<Id> inputs;std::optional<Tensor> value;std::vector<Stamp> stamps;
 size_t length=0,start=0,step=1;bool leaf=false;
};
class Graph {
 mutable std::vector<Node> nodes_;LeafGradients leaf_grads_;bool consumed_=false;
 size_t budget_; bool direct_; mutable size_t peak_=0;
 mutable std::vector<std::weak_ptr<Storage>> owners_;
 mutable std::vector<Storage*> external_;
 void begin()const{
  external_.clear();std::unordered_map<Storage*,size_t> refs;for(auto&n:nodes_)if(n.value)++refs[n.value->owner.get()];
  for(auto&w:owners_)if(auto p=w.lock())if(p.use_count()>long(refs[p.get()]+1))external_.push_back(p.get());
 }
 size_t live()const{size_t bytes=0;for(auto&w:owners_)if(auto p=w.lock())if(std::find(external_.begin(),external_.end(),p.get())==external_.end())bytes+=p->data.size()*sizeof(double);return bytes;}
 void room(size_t bytes)const{
  auto fits=[&](){auto n=live();return n<=budget_ && bytes<=budget_-n;};
  if(!fits())for(auto&n:nodes_)if(!n.leaf&&n.value){n.value.reset();if(fits())break;}
  if(!fits())throw std::runtime_error("activation budget exhausted");
 }
 Tensor materialize(Op op,const Tensor&a,const Tensor&b={})const{
  size_t count=op==Op::Sum?1:a.length;
  room(count*sizeof(double));auto out=forward(op,a,b);owners_.push_back(out.owner);peak_=std::max(peak_,live());return out;
 }
 Id record(Op op,std::vector<Id> parents,Tensor out,std::vector<Stamp> stamps,size_t start=0,size_t step=1){
  stamps.emplace_back(out);auto n=out.length;
  nodes_.push_back({op,std::move(parents),std::move(out),std::move(stamps),n,start,step,op==Op::Leaf});leaf_grads_.ensure_node();if(direct_)drop_all();return nodes_.size()-1;
 }
 Id apply(Op op,Id a,std::optional<Id>b={}){
  if(consumed_)throw std::runtime_error("graph consumed");
  begin();auto av=get_impl(a);Tensor bv;if(b)bv=get_impl(*b);
  std::vector<Stamp> stamps{Stamp(av)};if(b)stamps.emplace_back(bv);
  auto out=materialize(op,av,bv);std::vector<Id> parents{a};if(b)parents.push_back(*b);
  return record(op,std::move(parents),std::move(out),std::move(stamps));
 }
public:
 explicit Graph(size_t budget=std::numeric_limits<size_t>::max(),bool direct=false):budget_(budget),direct_(direct){}
 Id leaf(std::vector<double> v){if(consumed_)throw std::runtime_error("graph consumed");begin();return record(Op::Leaf,{},Tensor::from(std::move(v)),{});}
 Id view(Id a,size_t start,size_t n,size_t step=1){
  if(consumed_)throw std::runtime_error("graph consumed");
  begin();auto t=get_impl(a);auto out=t.slice(start,n,step);
  return record(Op::View,{a},out,{Stamp(t)},start,step);
 }
 Id add(Id a,Id b){return apply(Op::Add,a,b);}
 Id mul(Id a,Id b){return apply(Op::Mul,a,b);}
 Id tanh(Id a){return apply(Op::Tanh,a);}
 Id sum(Id a){return apply(Op::Sum,a);}
 Tensor get(Id id)const{begin();return get_impl(id);}
private:
 Tensor get_impl(Id id)const{
  if(consumed_)throw std::runtime_error("graph consumed");
  auto&n=nodes_.at(id);for(const auto&s:n.stamps)s.validate();
  if(n.value && (!direct_ || n.leaf))return *n.value;
  auto a=get_impl(n.inputs[0]);Tensor out;
  if(n.op==Op::View)out=a.slice(n.start,n.length,n.step);
  else {Tensor b;if(n.inputs.size()==2)b=get_impl(n.inputs[1]);out=materialize(n.op,a,b);}
  if(!direct_){n.stamps.emplace_back(out);n.value=out;}return out;
 }
public:
 void assign(Id id,const std::vector<double>&v){auto t=get(id);t.assign(v);}
 void drop_activation(Id id){auto&n=nodes_.at(id);if(n.leaf)throw std::invalid_argument("leaf cannot be dropped");n.value.reset();}
 void drop_all()const{for(auto&n:nodes_)if(!n.leaf)n.value.reset();}
 void backward(Id root,bool retain=true,double seed=1.0);
 const Gradient& grad(Id id)const{return leaf_grads_.get(id);}
 void zero_grad(){leaf_grads_.clear();}
 const std::vector<Node>& nodes()const{return nodes_;}
 size_t size()const{return nodes_.size();}
 size_t activation_peak()const{return peak_;}
 size_t activation_live()const{return live();}
 size_t metadata_bytes()const{size_t b=external_.capacity()*sizeof(Storage*)+leaf_grads_.metadata_bytes()+nodes_.capacity()*sizeof(Node)+owners_.capacity()*sizeof(std::weak_ptr<Storage>);for(auto&n:nodes_)b+=n.inputs.capacity()*sizeof(Id)+n.stamps.capacity()*sizeof(Stamp);return b;}
 // At a public call boundary, count each external owner once, irrespective of aliases.
 size_t external_bytes()const{
  std::unordered_map<Storage*,size_t> refs;for(auto&n:nodes_)if(n.value)++refs[n.value->owner.get()];
  size_t bytes=0;for(auto&w:owners_)if(auto p=w.lock())if(p.use_count()>long(refs[p.get()]+1))bytes+=p->data.size()*sizeof(double);return bytes;
 }
};
}
