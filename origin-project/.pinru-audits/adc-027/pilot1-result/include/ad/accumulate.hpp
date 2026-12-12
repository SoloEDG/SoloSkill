#pragma once
#include <vector>
#include <stdexcept>
#include <utility>
#include <memory>
#include <algorithm>
namespace ad {
struct GradientMemory {inline static size_t live=0,peak=0;static void reset_peak(){peak=live;}};
template<class T>struct GradientAllocator {
 using value_type=T;
 GradientAllocator()=default;template<class U>GradientAllocator(const GradientAllocator<U>&){}
 T* allocate(size_t n){auto p=std::allocator<T>{}.allocate(n);GradientMemory::live+=n*sizeof(T);GradientMemory::peak=std::max(GradientMemory::peak,GradientMemory::live);return p;}
 void deallocate(T*p,size_t n){GradientMemory::live-=n*sizeof(T);std::allocator<T>{}.deallocate(p,n);}
 template<class U>bool operator==(const GradientAllocator<U>&)const{return true;}
 template<class U>bool operator!=(const GradientAllocator<U>&)const{return false;}
};
using Gradient=std::vector<double,GradientAllocator<double>>;

inline void accumulate(Gradient&to,const Gradient&from){
 if(to.empty())to.assign(from.size(),0.0);
 if(to.size()!=from.size())throw std::invalid_argument("gradient shape");
 for(size_t i=0;i<from.size();++i)to[i]+=from[i];
}
// Owns public leaf gradient state. A failed preparation never partially commits.
class LeafGradients {
 std::vector<Gradient> values_;
public:
 void ensure_node(){values_.emplace_back();}
 size_t metadata_bytes()const{return values_.capacity()*sizeof(Gradient);}
 const Gradient& get(size_t id)const{return values_.at(id);}
 void clear(){for(auto&g:values_)g.clear();}
 void commit(const std::vector<std::pair<size_t,Gradient>>&changes){
  auto next=values_;
  for(const auto&item:changes)accumulate(next.at(item.first),item.second);
  values_.swap(next);
 }
};
}
