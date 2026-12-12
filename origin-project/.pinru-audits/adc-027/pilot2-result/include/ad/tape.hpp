#pragma once
#include "kernels.hpp"
#include "saved.hpp"
#include "accumulate.hpp"
#include <optional>
namespace ad {
using Id=size_t;
struct Node {
 Op op;std::vector<Id> inputs;std::optional<Tensor> value;std::vector<Stamp> stamps;
 size_t length=0,start=0,step=1;bool leaf=false;
};
class Graph {
 std::vector<Node> nodes_;LeafGradients leaf_grads_;bool consumed_=false;
 Id record(Op op,std::vector<Id> parents,Tensor out,size_t start=0,size_t step=1){
  if(consumed_)throw std::runtime_error("graph consumed");
  std::vector<Stamp> stamps;for(auto p:parents)stamps.emplace_back(get(p));stamps.emplace_back(out);
  auto n=out.length;nodes_.push_back({op,std::move(parents),std::move(out),std::move(stamps),n,start,step,op==Op::Leaf});leaf_grads_.ensure_node();return nodes_.size()-1;
 }
public:
 Id leaf(std::vector<double> v){return record(Op::Leaf,{},Tensor::from(std::move(v)));}
 Id view(Id a,size_t start,size_t n,size_t step=1){return record(Op::View,{a},get(a).slice(start,n,step),start,step);}
 Id add(Id a,Id b){return record(Op::Add,{a,b},forward(Op::Add,get(a),get(b)));}
 Id mul(Id a,Id b){return record(Op::Mul,{a,b},forward(Op::Mul,get(a),get(b)));}
 Id tanh(Id a){return record(Op::Tanh,{a},forward(Op::Tanh,get(a)));}
 Id sum(Id a){return record(Op::Sum,{a},forward(Op::Sum,get(a)));}
 Tensor get(Id id)const{
  const auto&n=nodes_.at(id);for(const auto&s:n.stamps)s.validate();
  if(n.value)return *n.value;
  if(n.op==Op::Tanh)return forward(Op::Tanh,get(n.inputs[0]));
  throw std::runtime_error("activation unavailable");
 }
 void assign(Id id,const std::vector<double>&v){auto t=get(id);t.assign(v);}
 void drop_activation(Id id){auto&n=nodes_.at(id);if(n.op!=Op::Tanh)throw std::invalid_argument("only tanh recompute supported");n.value.reset();}
 // Pure request: output follows leaves order, including duplicate selections.
 std::vector<std::vector<double>> vjp(const std::vector<Id>& roots,const std::vector<double>& seeds,const std::vector<Id>& leaves)const;
 void backward(Id root,bool retain=true,double seed=1.0);
 const std::vector<double>& grad(Id id)const{return leaf_grads_.get(id);}
 void zero_grad(){leaf_grads_.clear();}
 const std::vector<Node>& nodes()const{return nodes_;}
 size_t size()const{return nodes_.size();}
};
}
