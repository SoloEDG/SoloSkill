#include "kernel.hpp"
#include <algorithm>
namespace adc {
bool better(const Hit&a,const Hit&b){return a.distance<b.distance||(a.distance==b.distance&&a.id<b.id);}
void TopK::offer(Hit h){if(!k_)return;if(hits_.size()<k_){hits_.push_back(h);std::push_heap(hits_.begin(),hits_.end(),better);}else if(better(h,hits_.front())){std::pop_heap(hits_.begin(),hits_.end(),better);hits_.back()=h;std::push_heap(hits_.begin(),hits_.end(),better);}}
void TopK::merge(std::span<const Hit> hits){for(auto h:hits)offer(h);}
std::vector<Hit> TopK::drain(){std::sort(hits_.begin(),hits_.end(),better);return std::move(hits_);}
std::vector<Hit> TopK::finish(){auto out=hits_;std::sort(out.begin(),out.end(),better);return out;}
}
