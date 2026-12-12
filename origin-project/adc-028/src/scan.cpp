#include "kernel.hpp"
#include <cmath>
#include <stdexcept>
namespace adc {
Result search(const Snapshot&s,std::span<const float>q,size_t k,std::optional<int>a,const std::function<void(Id)>& visit){
 if(q.size()!=s.dimension)throw std::invalid_argument("query dimension");for(float x:q)if(!std::isfinite(x))throw std::invalid_argument("non-finite query");
 TopK top(k);size_t n=0;
 auto consume=[&](const Row&r){if(visit)visit(r.id);++n;top.offer({r.id,distance(q,r.block->values)});};
 if(k){if(a){for(auto id:s.filter.ids(*a))consume(s.catalog.rows().at(id));}else for(auto&[id,r]:s.catalog.rows())consume(r);}
 return {s.version,n,top.finish()};
}
}
