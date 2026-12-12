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

BatchResult Store::batch(const std::vector<Change>& changes){
 std::lock_guard lock(mutex_);BatchResult result{false,head_->version,{}};std::set<Id> ids;
 for(const auto& change:changes){
  if(!ids.insert(change.id).second)throw std::invalid_argument("duplicate identity");
  if(change.values){if(change.values->size()!=dimension_)throw std::invalid_argument("dimension");for(float x:*change.values)if(!std::isfinite(x))throw std::invalid_argument("nonfinite");}
  auto row=head_->catalog.rows().find(change.id);
  if(row==head_->catalog.rows().end()||row->second.revision!=change.expected)result.conflicts.push_back(change.id);
 }
 if(!result.conflicts.empty()||changes.empty())return result;
 auto catalog=head_->catalog;
 for(const auto& change:changes){if(change.values)catalog.put(change.id,change.attribute,std::make_shared<Block>(*change.values));else catalog.erase(change.id);}
 auto next=std::make_shared<Snapshot>(head_->version+1,dimension_,std::move(catalog));head_=next;return {true,next->version,{}};
}
}
