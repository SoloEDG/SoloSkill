#include "nnls/solver.hpp"
#include <algorithm>
namespace nnls {
Pattern analyze(const Graph& g){Pattern p;for(auto [id,v]:g.variables()){(void)v;p.index[id]=int(p.columns.size());p.columns.push_back(id);}for(const auto& [id,f]:g.factors()){p.rows.push_back(id);std::vector<int>d;for(auto var:f.variables)d.push_back(p.index.at(var));std::sort(d.begin(),d.end());d.erase(std::unique(d.begin(),d.end()),d.end());p.dependencies.push_back(std::move(d));}return p;}
}
