#include "kernel.hpp"
#include <cassert>
#include <thread>
#include <iostream>
#include <chrono>
#include <algorithm>
#include <limits>
#include <condition_variable>
using namespace adc;
std::vector<Change> group(const Snapshot&s){std::vector<Change>out;for(Id id=0;id<100;++id)out.push_back({id,s.catalog.rows().at(id).revision,2,id%2?std::optional<std::vector<float>>{}:std::vector<float>(64,0.2f)});return out;}
void load(Store&s){for(Id id=0;id<4000;++id)s.put(id,1,std::vector<float>(64,0.1f));}
int main(){
 {Store s(1);s.put(1,3,{1});s.put(2,3,{2});std::mutex m;std::condition_variable cv;bool entered=false,go=false;Result result;
 std::thread reader([&]{auto snap=s.pin();result=search(*snap,std::vector<float>{0},2,3,[&](Id id){if(id==1){std::unique_lock lock(m);entered=true;cv.notify_all();cv.wait(lock,[&]{return go;});}});});
 {std::unique_lock lock(m);cv.wait(lock,[&]{return entered;});}
 assert(s.batch({{1,1,0,{}},{2,1,4,std::vector<float>{4}}}).committed);s.put(1,4,{8});assert(search(*s.pin(),std::vector<float>{0},2,3).hits.empty());
 {std::lock_guard lock(m);go=true;}cv.notify_all();reader.join();assert(result.version==2&&result.hits.size()==2&&result.hits[0].id==1&&result.hits[0].distance==1&&result.hits[1].distance==4);}

 {Store s(64);load(s);auto old=s.pin();auto changes=group(*old);auto before=Block::live_bytes.load();BatchResult r1,r2;std::thread a([&]{r1=s.batch(changes);}),b([&]{r2=s.batch(changes);});a.join();b.join();assert(r1.committed!=r2.committed);assert(s.pin()->version==4001);assert(old->catalog.rows().size()==4000);assert(s.pin()->catalog.rows().size()==3950);assert(search(*old,std::vector<float>(64),5000,1).hits.size()==4000);assert(search(*s.pin(),std::vector<float>(64),5000,2).hits.size()==50);assert(Block::live_bytes==before+50*64*sizeof(float));auto v=s.pin()->version;assert(!s.batch(changes).committed&&s.pin()->version==v);s.put(1,9,std::vector<float>(64));assert(!s.batch({changes[1]}).committed);assert(s.pin()->catalog.rows().at(1).revision==2);
 auto bad=changes;bad[0].values->at(0)=std::numeric_limits<float>::infinity();try{s.batch(bad);assert(false);}catch(const std::invalid_argument&){}auto pin=s.pin();assert(pin->version==4002);try{s.batch({{0,2,3,std::vector<float>(64)},{0,2,3,std::vector<float>(64)}});assert(false);}catch(const std::invalid_argument&){}assert(s.pin()->version==pin->version);}
 assert(Block::live_bytes==0);std::vector<double> bat,seq;size_t batch_peak=0,serial_peak=0;
 for(int mode=0;mode<2;++mode)for(int rep=0;rep<5;++rep){Store s(64);load(s);auto pinned=s.pin();auto c=group(*pinned);auto t=std::chrono::steady_clock::now();if(!mode){assert(s.batch(c).committed);batch_peak=std::max(batch_peak,Block::live_bytes.load());}else{for(auto&x:c){if(x.values)s.put(x.id,x.attribute,*x.values);else s.erase(x.id);serial_peak=std::max(serial_peak,Block::live_bytes.load());}}auto ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count();(mode?seq:bat).push_back(ms);std::cout<<(mode?"serial":"batch")<<" rep="<<rep<<" ms="<<ms<<"\n";}
 std::sort(bat.begin(),bat.end());std::sort(seq.begin(),seq.end());std::cout<<"median batch="<<bat[2]<<" serial="<<seq[2]<<" live_bytes_end_samples_batch="<<batch_peak<<" serial_peak_between_operations="<<serial_peak<<"\n";assert(bat[2]<=seq[2]);assert(batch_peak<=serial_peak);std::cout<<"PASS core/concurrent_conflict/old_snapshot/reinsert/invalid/duplicate/budget_samples\n";
}
