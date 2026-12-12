#include "kernel.hpp"
#include <algorithm>
#include <chrono>
#include <iostream>
#include <random>
using namespace adc;using Clock=std::chrono::steady_clock;
template<class F> double timing(F f){auto t=Clock::now();f();return std::chrono::duration<double,std::milli>(Clock::now()-t).count();}
int main(){Store store(64);std::mt19937 gen(28);size_t sink=0;std::vector<float> q(64,0.5f);
 auto load=timing([&]{for(size_t id=0;id<4000;++id){std::vector<float>v(64);for(auto&x:v)x=float(gen()%1024)/1024;store.put(id,id%100,std::move(v));}});auto s=store.pin();
 std::cout<<"seed=28 n=4000 d=64 k=10 query_batch=64 warmup=1 repetitions=5 load_ms="<<load<<" vector_live_bytes="<<Block::live_bytes<<"\n";
 for(int attr:{-1,0}){for(int rep=-1;rep<5;++rep){double ms=timing([&]{for(int j=0;j<64;++j){auto r=search(*s,q,10,attr<0?std::optional<int>{}:attr);sink+=r.hits.size();}});if(rep>=0)std::cout<<"search attr="<<attr<<" rep="<<rep<<" ms="<<ms<<"\n";}}
 // Same semantics conventional exhaustive scan + full sort, including filter check.
 for(int rep=0;rep<5;++rep){double ms=timing([&]{for(int j=0;j<64;++j){std::vector<Hit>all;for(auto&[id,r]:s->catalog.rows())if(r.attribute==0)all.push_back({id,distance(q,r.block->values)});std::sort(all.begin(),all.end(),better);sink+=std::min<size_t>(10,all.size());}});std::cout<<"exhaustive_filter rep="<<rep<<" ms="<<ms<<"\n";}
 for(int rep=0;rep<5;++rep){double ms=timing([&]{for(int i=0;i<100;++i)store.put(i,i%100,std::vector<float>(64,0.1f));});std::cout<<"updates count=100 rep="<<rep<<" ms="<<ms<<"\n";}
 std::cout<<"sink="<<sink<<"\n";
}
