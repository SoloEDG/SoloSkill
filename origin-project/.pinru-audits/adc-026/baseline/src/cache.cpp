#include "nnls/solver.hpp"
namespace nnls {
const Pattern& StructureCache::get(const Graph& g){if(owner_!=&g||version_!=g.structure_version()){plan_=analyze(g);version_=g.structure_version();owner_=&g;++builds;}else ++hits;return plan_;}
void StructureCache::clear(){owner_=nullptr;plan_=Pattern{};}
}
