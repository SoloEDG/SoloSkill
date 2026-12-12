#include "parallel.hpp"
#include <cassert>
#include <iostream>
#include <random>
#include <chrono>
#include <algorithm>
using namespace adc;using Clock=std::chrono::steady_clock;
int main(){Parallel p;std::mt19937 gen(28);size_t queries=0;for(size_t n:{0,1,3,17,101}){Store s(7);for(size_t i=0;i<n;++i){std::vector<float>v(7);for(auto&x:v)x=int(gen()%5)-2;s.put(i,i%3,v);}auto snap=s.pin();std::vector<float>q(7);for(size_t workers=1;workers<=4;++workers)for(size_t k:{0,1,10,200})for(int a=-1;a<5;++a){std::optional<int>attr=a<0?std::optional<int>{}:a;auto r=p.run(snap,q,k,workers,attr),ref=search(*snap,q,k,attr);assert(r.hits==ref.hits&&r.examined==ref.examined&&r.version==ref.version);++queries;}}
 {Store s(8);for(size_t i=0;i<10;++i)s.put(i,1,std::vector<float>(8,1));std::vector<float>q(8);auto snap=s.pin();std::mutex m;std::condition_variable cv;bool paused=false,go=false;Result result;
 std::thread t([&]{result=p.run(snap,q,10,4,1,[&](Id id){if(id==0){std::unique_lock lock(m);paused=true;cv.notify_all();cv.wait(lock,[&]{return go;});}});});{std::unique_lock lock(m);cv.wait(lock,[&]{return paused;});}s.erase(0);s.put(0,2,std::vector<float>(8,2));{std::lock_guard lock(m);go=true;}cv.notify_all();t.join();assert(result.hits==search(*snap,q,10,1).hits);assert(result.version==10);assert(search(*s.pin(),q,10,1).hits.size()==9);
 try{p.run(snap,q,10,4,{},[](Id){throw std::runtime_error("injected");});assert(false);}catch(const std::runtime_error&){}assert(p.run(snap,q,10).hits==search(*snap,q,10).hits);
 std::vector<std::thread>ts;for(int i=0;i<4;++i)ts.emplace_back([&]{for(int j=0;j<20;++j)assert(p.run(snap,q,10).hits==search(*snap,q,10).hits);});for(auto&t2:ts)t2.join();}
 gen.seed(28);Store s(64);for(size_t i=0;i<4000;++i){std::vector<float>v(64);for(auto&x:v)x=float(gen()%1024)/1024;s.put(i,i%100,v);}auto snap=s.pin();std::vector<float>q(64,0.5f);size_t sink=0;
 for(int round=-1;round<5;++round){for(int mode=0;mode<2;++mode){auto start=Clock::now();for(int i=0;i<64;++i){auto r=mode?p.run(snap,q,10):search(*snap,q,10);sink+=r.hits.size();}auto ms=std::chrono::duration<double,std::milli>(Clock::now()-start).count();if(round>=0)std::cout<<"round="<<round<<" mode="<<(mode?"parallel":"serial")<<" ms="<<ms<<"\n";}}
 std::cout<<"PASS differential="<<queries<<" snapshot-delete-reinsert fault-recovery concurrency sink="<<sink<<"\n";
}
