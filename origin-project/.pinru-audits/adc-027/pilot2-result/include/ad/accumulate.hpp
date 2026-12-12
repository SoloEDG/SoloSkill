#pragma once
#include <vector>
#include "storage.hpp"
#include <stdexcept>
#include <utility>
namespace ad {
inline void accumulate(std::vector<double>&to,const std::vector<double>&from){
 if(to.empty())to.assign(from.size(),0.0);
 Memory::observe(to);
 if(to.size()!=from.size())throw std::invalid_argument("gradient shape");
 for(size_t i=0;i<from.size();++i)to[i]+=from[i];
}
// Owns public leaf gradient state. A failed preparation never partially commits.
class LeafGradients {
 std::vector<std::vector<double>> values_;
public:
 void ensure_node(){values_.emplace_back();}
 const std::vector<double>& get(size_t id)const{return values_.at(id);}
 void clear(){for(auto&g:values_)g.clear();}
 void commit(const std::vector<std::pair<size_t,std::vector<double>>>&changes){
  auto next=values_;for(const auto& g:next)Memory::observe(g);
  for(const auto&item:changes)accumulate(next.at(item.first),item.second);
  values_.swap(next);
 }
};
}
