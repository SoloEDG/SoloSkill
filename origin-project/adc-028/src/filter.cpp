#include "kernel.hpp"
namespace adc {
FilterIndex::FilterIndex(const Catalog& c){for(auto& [id,r]:c.rows())posting_[r.attribute].insert(id);}
const std::set<Id>& FilterIndex::ids(int a)const {static const std::set<Id> empty;auto it=posting_.find(a);return it==posting_.end()?empty:it->second;}
}
