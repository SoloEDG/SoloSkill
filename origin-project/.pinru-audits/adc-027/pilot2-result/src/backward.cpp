#include "ad/tape.hpp"
#include "ad/accumulate.hpp"
#include <functional>
namespace ad {
void Graph::backward(Id root,bool retain,double seed){
 if(consumed_)throw std::runtime_error("graph consumed");
 if(nodes_.at(root).length!=1)throw std::invalid_argument("scalar root required");
 std::vector<Id> order;std::vector<bool> seen(nodes_.size(),false);
 std::function<void(Id)> visit=[&](Id id){if(seen[id])return;seen[id]=true;for(auto p:nodes_[id].inputs)visit(p);order.push_back(id);};visit(root);
 // Preflight relevant saved versions before changing any public leaf gradient.
 for(auto id:order)for(const auto&s:nodes_[id].stamps)s.validate();
 std::vector<std::vector<double>> grads(nodes_.size());grads[root]={seed};Memory::observe(grads[root]);
 for(auto it=order.rbegin();it!=order.rend();++it){
  Id id=*it;const auto&n=nodes_[id];const auto&g=grads[id];
  if(n.leaf)continue;
  auto a=n.inputs[0];std::vector<double> ga(nodes_[a].length,0.0);Memory::observe(ga);
  if(n.op==Op::View){for(size_t i=0;i<n.length;++i)ga[n.start+i*n.step]+=g[i];}
  else if(n.op==Op::Sum){for(auto&x:ga)x=g[0];}
  else if(n.op==Op::Add){ga=g;Memory::observe(ga);accumulate(grads[n.inputs[1]],g);}
  else if(n.op==Op::Mul){auto av=get(a),bv=get(n.inputs[1]);std::vector<double> gb(n.length);Memory::observe(gb);for(size_t i=0;i<n.length;++i){ga[i]=g[i]*bv.at(i);gb[i]=g[i]*av.at(i);}accumulate(grads[n.inputs[1]],gb);}
  else if(n.op==Op::Tanh){auto y=get(id);for(size_t i=0;i<n.length;++i)ga[i]=g[i]*(1-y.at(i)*y.at(i));}
  accumulate(grads[a],ga);
 }
 std::vector<std::pair<size_t,std::vector<double>>> changes;
 for(auto id:order)if(nodes_[id].leaf)changes.emplace_back(id,std::move(grads[id]));
 leaf_grads_.commit(changes);
 if(!retain){for(auto&n:nodes_)if(!n.leaf)n.value.reset();consumed_=true;}
}
}

namespace ad {
std::vector<std::vector<double>> Graph::vjp(const std::vector<Id>& roots,
 const std::vector<double>& seeds,const std::vector<Id>& leaves)const {
 if(consumed_)throw std::runtime_error("graph consumed");
 if(roots.size()!=seeds.size())throw std::invalid_argument("root seed count");
 for(auto id:roots)if(nodes_.at(id).length!=1)throw std::invalid_argument("scalar root required");
 for(auto id:leaves)if(!nodes_.at(id).leaf)throw std::invalid_argument("leaf required");
 std::vector<Id> order;std::vector<bool> seen(nodes_.size(),false);
 // IDs are topologically ordered by construction; avoid recursive graph walks.
 for(auto id:roots)seen[id]=true;
 for(size_t i=nodes_.size();i-- >0;)if(seen[i])for(auto p:nodes_[i].inputs)seen[p]=true;
 for(size_t i=0;i<nodes_.size();++i)if(seen[i]) {
  for(const auto& stamp:nodes_[i].stamps)stamp.validate();
  order.push_back(i);
 }
 std::vector<std::vector<double>> grads(nodes_.size());
 for(size_t i=0;i<roots.size();++i) {
  auto& g=grads[roots[i]];if(g.empty())g.resize(1,0.0);Memory::observe(g);g[0]+=seeds[i];
 }
 auto prepare=[&](Id id)->std::vector<double>& {
  auto& g=grads[id];if(g.empty())g.resize(nodes_[id].length,0.0);Memory::observe(g);return g;
 };
 for(auto it=order.rbegin();it!=order.rend();++it) {
  Id id=*it;const auto& n=nodes_[id];if(n.leaf)continue;
  const auto& g=grads[id];auto a=n.inputs[0];auto& ga=prepare(a);
  if(n.op==Op::View)for(size_t i=0;i<n.length;++i)ga[n.start+i*n.step]+=g[i];
  else if(n.op==Op::Sum)for(auto& x:ga)x+=g[0];
  else if(n.op==Op::Add) {
   auto& gb=prepare(n.inputs[1]);for(size_t i=0;i<n.length;++i){ga[i]+=g[i];gb[i]+=g[i];}
  } else if(n.op==Op::Mul) {
   auto av=get(a),bv=get(n.inputs[1]);auto& gb=prepare(n.inputs[1]);
   for(size_t i=0;i<n.length;++i){ga[i]+=g[i]*bv.at(i);gb[i]+=g[i]*av.at(i);}
  } else if(n.op==Op::Tanh) {
   auto y=get(id);for(size_t i=0;i<n.length;++i)ga[i]+=g[i]*(1-y.at(i)*y.at(i));
  }
  std::vector<double>().swap(grads[id]);
 }
 std::vector<std::vector<double>> result;result.reserve(leaves.size());
 for(auto id:leaves) {
  if(grads[id].empty())result.emplace_back(nodes_[id].length,0.0);
  else result.push_back(grads[id]);
  Memory::observe(result.back());
 }
 return result;
}
}
