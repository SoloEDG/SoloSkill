#include "kernel.hpp"
#include <algorithm>
#include <cassert>
#include <condition_variable>
#include <iostream>
#include <random>
#include <thread>
using namespace adc;
int main(){
 {Store s(3);s.put(9,1,{1,0,0});s.put(2,1,{-1,0,0});s.put(1,2,{0,0,0});auto old=s.pin();std::vector<float>q(3);
 auto r=search(*old,q,9,1);assert(r.hits.size()==2&&r.hits[0].id==2&&r.examined==2);
 s.put(2,2,{0,0,0});s.erase(9);assert(search(*old,q,9,1).hits==r.hits);assert(search(*s.pin(),q,9,1).hits.empty());
 s.put(9,1,{3,0,0});assert(s.pin()->catalog.rows().at(9).revision==2);assert(old->catalog.rows().at(9).revision==1);
 auto v=s.pin()->version;try{s.put(8,1,{0});assert(false);}catch(const std::invalid_argument&){}assert(s.pin()->version==v);
 assert(search(*old,q,0).hits.empty());assert(search(*old,q,2,99).hits.empty());
 TopK t(2);std::vector<Hit>a{{9,1},{1,1}},b{{4,0},{2,1}};t.merge(a);t.merge(b);assert((t.finish()==std::vector<Hit>{{4,0},{1,1}}));
 }
 assert(Block::live_bytes==0);
 {Store s(4);std::mt19937 rng(28);std::vector<float>q(4,0);
 for(int step=0;step<700;++step){auto id=rng()%70;if(rng()%4==0)s.erase(id);else{std::vector<float>v(4);for(auto&x:v)x=int(rng()%9)-4;s.put(id,rng()%7,std::move(v));}
 auto snap=s.pin();for(int attr=-1;attr<8;++attr){std::vector<Hit> ref;for(auto&[id,row]:snap->catalog.rows()){if(attr>=0&&row.attribute!=attr)continue;long double sum=0;for(auto x:row.block->values)sum+=static_cast<long double>(x)*x;ref.push_back({id,double(sum)});}std::sort(ref.begin(),ref.end(),better);if(ref.size()>11)ref.resize(11);assert(search(*snap,q,11,attr<0?std::optional<int>{}:attr).hits==ref);}}
 }
 {Store s(8);s.put(1,7,std::vector<float>(8,1));auto baseline=Block::live_bytes.load();std::mutex m;std::condition_variable cv;bool entered=false,go=false;Result r;
 std::thread reader([&]{auto snap=s.pin();r=search(*snap,std::vector<float>(8),1,7,[&](Id){std::unique_lock lock(m);entered=true;cv.notify_all();cv.wait(lock,[&]{return go;});});});
 {std::unique_lock lock(m);cv.wait(lock,[&]{return entered;});}s.erase(1);s.put(1,8,std::vector<float>(8,2));assert(Block::live_bytes==baseline*2);assert(search(*s.pin(),std::vector<float>(8),1,7).hits.empty());{std::lock_guard lock(m);go=true;}cv.notify_all();reader.join();assert(r.version==1&&r.hits[0].distance==8);assert(Block::live_bytes==baseline);
 }
 assert(Block::live_bytes==0);
 std::cout<<"PASS ordering/filter/update/reinsert/reject/empty/merge; 6300 differential queries; paused deletion/reuse/reclamation\n";
}
