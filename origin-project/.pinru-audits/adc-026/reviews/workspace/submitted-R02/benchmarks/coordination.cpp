#include "nnls/solver.hpp"
#include <chrono>
#include <cstdlib>
#include <iostream>
#include <iomanip>
#include <new>
#include <algorithm>
#include <cstddef>
struct alignas(std::max_align_t) Header{std::size_t bytes;};
static std::size_t live=0,peak=0;
void*operator new(std::size_t n){auto*p=static_cast<Header*>(std::malloc(sizeof(Header)+n));if(!p)throw std::bad_alloc();p->bytes=n;live+=n;peak=std::max(peak,live);return p+1;}
void operator delete(void*p)noexcept{if(p){auto*h=static_cast<Header*>(p)-1;live-=h->bytes;std::free(h);}}
void operator delete(void*p,std::size_t)noexcept{::operator delete(p);}
void*operator new[](std::size_t n){return ::operator new(n);}
void operator delete[](void*p)noexcept{::operator delete(p);}
void operator delete[](void*p,std::size_t)noexcept{::operator delete(p);}
#include <cmath>
#include <fstream>
namespace nnls {Report strict_optimize(Graph&,StructureCache&,Options={});}
using namespace nnls;
#include "../tests/fixtures.hpp"
int main(){
 std::cout<<std::setprecision(17);
 std::cout<<"groups,scaled,narrow,prior,method,repeat,seconds,peak_bytes,multiplies,nonzeros,status,cost,gradient,independent_cost,independent_gradient,accepted,rejected,linear_iterations,predicted,linear_residual,linear_target,linear_reason\n";
 int failures=0;
 for(int groups:{32,128})for(bool scaled:{false,true})for(bool narrow:{false,true})for(double prior:{1.,1e-4,1e-8,1e-12}){
 double med[2]{},costs[2]{};std::size_t peaks[2]{},products[2]{};
 for(int method=0;method<2;++method){std::vector<double> times;
 for(int repeat=-1;repeat<5;++repeat){auto g=fixture(groups,scaled,narrow,prior);StructureCache cache;work={};auto base=live;peak=live;
 auto start=std::chrono::steady_clock::now();auto r=method?optimize(g,cache):strict_optimize(g,cache);double sec=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();auto extra=peak-base;auto measured=work;
 auto [c,gi]=evidence(g);auto h=linearize(g,cache.get(g));double native=0;for(double v:h.gradient)native=std::max(native,std::abs(v));
 if(r.status=="converged"&&(native>1e-9||gi>1e-9))++failures;
 if(!std::isfinite(c)||std::abs(c-r.final_cost)>1e-8*std::max(1.,c))++failures;
 if(repeat<0)continue;
 times.push_back(sec);peaks[method]=std::max(peaks[method],extra);products[method]=measured.multiplies;costs[method]=r.final_cost;
 std::cout<<groups<<','<<scaled<<','<<narrow<<','<<prior<<','<<(method?"scheduled":"strict")<<','<<repeat<<','<<sec<<','<<extra<<','<<measured.multiplies<<','<<measured.nonzeros<<','<<r.status<<','<<r.final_cost<<','<<native<<','<<c<<','<<gi<<','<<r.accepted<<','<<r.rejected<<','<<r.linear_iterations<<','<<r.predicted<<','<<r.linear_residual<<','<<r.linear_target<<','<<r.linear_reason<<'\n';
 }std::sort(times.begin(),times.end());med[method]=times[2];}
 bool ok=med[1]<=med[0]&&peaks[1]<=peaks[0]&&products[1]<=products[0]&&std::abs(costs[1]-costs[0])<=1e-8;
 std::cerr<<groups<<','<<scaled<<','<<narrow<<','<<prior<<" time="<<med[1]/med[0]<<" peak="<<peaks[1]<<'/'<<peaks[0]<<" products="<<products[1]<<'/'<<products[0]<<" delta="<<costs[1]-costs[0]<<" pass="<<ok<<'\n';if(!ok)++failures;
 }std::cerr<<"failures="<<failures<<'\n';return failures?1:0;
}
