#include "kernel.hpp"
namespace adc {
void Catalog::put(Id id,int a,std::shared_ptr<const Block> b){auto revision=++revisions_[id]; rows_.insert_or_assign(id,Row{id,revision,a,std::move(b)});}
bool Catalog::erase(Id id){return rows_.erase(id)!=0;}
}
