#include "kernel.hpp"
#include <cmath>
#include <stdexcept>
namespace adc {
Snapshot::Snapshot(uint64_t v,size_t d,Catalog c):version(v),dimension(d),catalog(std::move(c)),filter(catalog){}
Store::Store(size_t d):dimension_(d){if(!d)throw std::invalid_argument("zero dimension");head_=std::make_shared<Snapshot>(0,d,Catalog{});}
std::shared_ptr<const Snapshot> Store::pin()const {std::lock_guard lock(mutex_);return head_;}
uint64_t Store::put(Id id,int a,std::vector<float> v){
 if(v.size()!=dimension_)throw std::invalid_argument("dimension");
 for(float x:v)if(!std::isfinite(x))throw std::invalid_argument("non-finite");
 auto b=std::make_shared<Block>(std::move(v));std::lock_guard lock(mutex_);
 auto c=head_->catalog;c.put(id,a,std::move(b));auto n=std::make_shared<Snapshot>(head_->version+1,dimension_,std::move(c));head_=n;return n->version;
}
uint64_t Store::erase(Id id){std::lock_guard lock(mutex_);auto c=head_->catalog;if(!c.erase(id))return head_->version;auto n=std::make_shared<Snapshot>(head_->version+1,dimension_,std::move(c));head_=n;return n->version;}
}
