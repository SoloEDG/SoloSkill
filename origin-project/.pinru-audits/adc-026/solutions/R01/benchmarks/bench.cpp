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
int main(){std::cout<<std::setprecision(17)<<"{\"protocol\":\"warmup1 repeat5; O3; live C++ allocation payload, excludes pre-existing graph\",\"raw\":[";bool first=true;
for(int groups:{32,128}){auto warm=nnls::regression(groups);nnls::StructureCache wc;nnls::optimize(warm,wc);for(int repeat=0;repeat<5;++repeat){auto g=nnls::regression(groups);nnls::StructureCache cache;auto base=live;peak=live;auto start=std::chrono::steady_clock::now();auto r=nnls::optimize(g,cache);auto secs=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();auto extra=peak-base;if(!first)std::cout<<",";first=false;std::cout<<"{\"groups\":"<<groups<<",\"round\":"<<repeat<<",\"seconds\":"<<secs<<",\"peak_extra_bytes\":"<<extra<<",\"status\":\""<<r.status<<"\",\"final_cost\":"<<r.final_cost<<",\"accepted\":"<<r.accepted<<",\"linear_iterations\":"<<r.linear_iterations<<"}";if(r.status!="converged")return 2;}}
std::cout<<"]}\n";}
