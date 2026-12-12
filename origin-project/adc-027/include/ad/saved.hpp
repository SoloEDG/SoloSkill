#pragma once
#include "view.hpp"
namespace ad {
struct Stamp {
 std::weak_ptr<Storage> storage;size_t version;
 explicit Stamp(const Tensor&t):storage(t.owner),version(t.owner->version){}
 void validate()const{if(auto p=storage.lock();p&&p->version!=version)throw std::runtime_error("saved storage modified");}
};
}
