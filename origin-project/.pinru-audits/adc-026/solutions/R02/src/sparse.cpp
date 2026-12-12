#include "nnls/solver.hpp"
#include <cmath>
#include <stdexcept>
namespace nnls {
thread_local Work work;
Csr linearize(const Graph& g,const Pattern& p){Csr h;h.n=int(p.columns.size());h.gradient.assign(h.n,0);std::map<std::pair<int,int>,double> entries;for(int i=0;i<h.n;++i)entries[{i,i}]=0;
for(std::size_t r=0;r<p.rows.size();++r){auto row=evaluate(g.factors().at(p.rows[r]),g.variables());for(auto [id,j]:row.jacobian){int i=p.index.at(id);h.gradient[i]+=j*row.residual;for(auto [other,k]:row.jacobian)entries[{i,p.index.at(other)}]+=j*k;}}
h.offsets.assign(h.n+1,0);for(auto [ij,v]:entries){if(!std::isfinite(v))throw std::domain_error("nonfinite normal matrix");++h.offsets[ij.first+1];h.columns.push_back(ij.second);h.values.push_back(v);}for(int i=0;i<h.n;++i){h.offsets[i+1]+=h.offsets[i];if(!std::isfinite(h.gradient[i]))throw std::domain_error("nonfinite gradient");}return h;}
std::vector<double>Csr::multiply(const std::vector<double>& x,double damping)const{std::vector<double> y; multiply_into(x,y,damping);return y;}
void Csr::multiply_into(const std::vector<double>& x,std::vector<double>& y,double damping)const{
 if(int(x.size())!=n||&x==&y)throw std::invalid_argument("matvec shape/alias");
 ++work.multiplies;work.nonzeros+=values.size();y.resize(n);
 for(int i=0;i<n;++i){y[i]=damping*x[i];for(int k=offsets[i];k<offsets[i+1];++k)y[i]+=values[k]*x[columns[k]];}
}
double Csr::diagonal(int i)const{for(int k=offsets.at(i);k<offsets.at(i+1);++k)if(columns[k]==i)return values[k];return 0;}
std::size_t Csr::bytes()const{return offsets.size()*sizeof(int)+columns.size()*sizeof(int)+(values.size()+gradient.size())*sizeof(double);}
}
