#include "ad/tape.hpp"
#include <algorithm>
#include <chrono>
#include <cstdlib>
#include <iostream>
#include <iomanip>
#include <new>
// Exact requested native heap bytes, including vectors, gradients, metadata and
// allocator-independent object sizes. malloc bookkeeping/RSS are not included.
namespace heap {size_t live=0,peak=0,doubles=0,double_peak=0;struct alignas(std::max_align_t) Header{size_t size;bool is_double;};}
void* operator new(size_t n){auto p=static_cast<heap::Header*>(std::malloc(sizeof(heap::Header)+n));if(!p)throw std::bad_alloc();p->size=n;p->is_double=false;heap::live+=n;heap::peak=std::max(heap::peak,heap::live);return p+1;}
void operator delete(void* q)noexcept{if(q){auto p=static_cast<heap::Header*>(q)-1;heap::live-=p->size;if(p->is_double)heap::doubles-=p->size;std::free(p);}}
void* operator new[](size_t n){return ::operator new(n);}void operator delete[](void* p)noexcept{::operator delete(p);}
void operator delete(void* p,size_t)noexcept{::operator delete(p);}void operator delete[](void* p,size_t)noexcept{::operator delete(p);}
void mark_double(const void* q){auto p=static_cast<const heap::Header*>(q)-1;if(!p->is_double){const_cast<heap::Header*>(p)->is_double=true;heap::doubles+=p->size;heap::double_peak=std::max(heap::double_peak,heap::doubles);}}
using namespace ad;using Grad=std::vector<std::vector<double>>;
constexpr size_t N=65536;
std::vector<double> input(int j){std::vector<double> v(N);Memory::observe(v);for(size_t i=0;i<N;++i)v[i]=.02+.01*std::sin(i*.1+j);return v;}
struct Model{Graph g;std::vector<Id> leaves;Id trunk;Model(){for(int j=0;j<8;++j)leaves.push_back(g.leaf(input(j)));trunk=leaves[0];for(int j=0;j<32;++j)trunk=g.add(trunk,g.mul(g.tanh(trunk),leaves[j%8]));}Id root(int k){auto v=g.view(trunk,k,N/2),z=g.view(leaves[k%8],k,N/2,0);return g.sum(g.mul(v,z));}};
double seed(int k){return (k%3==0?-.7:1.2)/(k+1);}
Grad shared(bool verify){Model m;std::vector<Id> roots;std::vector<double> seeds;seeds.reserve(16);Memory::observe(seeds);for(int k=0;k<16;++k){roots.push_back(m.root(k));seeds.push_back(seed(k));}auto result=m.g.vjp(roots,seeds,m.leaves);
 if(verify){if(result!=m.g.vjp(roots,seeds,m.leaves))throw std::runtime_error("repeat");try{m.g.vjp(roots,{},m.leaves);throw 1;}catch(const std::invalid_argument&){}if(result!=m.g.vjp(roots,seeds,m.leaves))throw std::runtime_error("recovery");for(auto l:m.leaves)if(!m.g.grad(l).empty())throw std::runtime_error("public grad modified");}return result;}
Grad independent(){Grad out;out.reserve(8);for(int j=0;j<8;++j){out.emplace_back(N,0);Memory::observe(out.back());}for(int k=0;k<16;++k){Model m;auto r=m.root(k);m.g.backward(r,true,seed(k));for(int j=0;j<8;++j){auto& v=m.g.grad(m.leaves[j]);for(size_t i=0;i<N;++i)out[j][i]+=v[i];}}return out;}
struct Stats{double seconds;size_t heap_peak,storage_peak,double_peak;};
Stats measure(bool independent_mode){auto base=heap::live;heap::peak=base;auto db=heap::doubles;heap::double_peak=db;Memory::reset_peak();auto t=std::chrono::steady_clock::now();{auto r=independent_mode?independent():shared(false);volatile double checksum=0;for(auto& v:r)for(double x:v)checksum+=x;}double dt=std::chrono::duration<double>(std::chrono::steady_clock::now()-t).count();if(Memory::live)throw std::runtime_error("storage leak");if(heap::live!=base)throw std::runtime_error("heap leak");return {dt,heap::peak-base,Memory::peak,heap::double_peak-db};}
int main(){Memory::double_observer=mark_double;auto a=shared(true),b=independent();double err=0;for(int j=0;j<8;++j)for(size_t i=0;i<N;++i)err=std::max(err,std::abs(a[j][i]-b[j][i]));a.clear();a.shrink_to_fit();b.clear();b.shrink_to_fit();
 std::vector<double> ts,tr;ts.reserve(5);tr.reserve(5);size_t hs=0,hr=0,ss=0,sr=0,ds=0,dr=0;
 for(int i=0;i<5;++i){auto s=measure(false),r=measure(true);ts.push_back(s.seconds);tr.push_back(r.seconds);hs=std::max(hs,s.heap_peak);hr=std::max(hr,r.heap_peak);ss=std::max(ss,s.storage_peak);sr=std::max(sr,r.storage_peak);ds=std::max(ds,s.double_peak);dr=std::max(dr,r.double_peak);}
 std::sort(ts.begin(),ts.end());std::sort(tr.begin(),tr.end());std::cout<<std::setprecision(17)<<"{\"max_error\":"<<err<<",\"shared_median_seconds\":"<<ts[2]<<",\"reference_median_seconds\":"<<tr[2]<<",\"shared_native_heap_peak_bytes\":"<<hs<<",\"reference_native_heap_peak_bytes\":"<<hr<<",\"shared_storage_peak_bytes\":"<<ss<<",\"reference_storage_peak_bytes\":"<<sr<<",\"heap_live_after\":"<<heap::live<<",\"storage_live_after\":"<<Memory::live<<"}\n";
 std::cout<<"double_peak_bytes shared="<<ds<<" reference="<<dr<<"\n";
 return err>1e-9||ts[2]>tr[2]||hs>hr||ds>dr?1:0;}
