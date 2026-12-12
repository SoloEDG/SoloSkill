#pragma once
#include "kernel.hpp"
#include <condition_variable>
#include <thread>
#include <array>
#include <cmath>
#include <stdexcept>
namespace adc {
class Parallel {
 std::mutex query_mutex_,m_;std::condition_variable start_,done_;bool stop_=false;size_t generation_=0,finished_=0;
 const Snapshot* snapshot_=nullptr;std::span<const float> q_;size_t k_=0,workers_=4;std::optional<int> attr_;std::function<void(Id)> visit_;
 std::array<std::vector<Hit>,4> hits_;std::array<size_t,4> counts_{};std::array<std::exception_ptr,4> errors_{};
 std::vector<std::thread> threads_;
 std::shared_ptr<const Snapshot> cached_;
 using It=std::map<Id,Row>::const_iterator;std::array<It,5> bounds_;size_t cached_workers_=0;
 void loop(size_t worker){size_t gen=0;for(;;){
 {std::unique_lock lock(m_);start_.wait(lock,[&]{return stop_||generation_!=gen;});if(stop_)return;gen=generation_;}
 counts_[worker]=0;errors_[worker]={};hits_[worker].clear();
 try{if(worker<workers_){auto a=bounds_[worker],b=bounds_[worker+1];TopK top(k_);
 for(auto i=a;i!=b;++i){auto&r=i->second;if(attr_&&*attr_!=r.attribute)continue;if(visit_)visit_(r.id);++counts_[worker];top.offer({r.id,distance(q_,r.block->values)});}hits_[worker]=top.drain();}}
 catch(...){errors_[worker]=std::current_exception();}
 {std::lock_guard lock(m_);++finished_;}done_.notify_one();}}
 public:
 Parallel(){try{for(size_t i=0;i<4;++i)threads_.emplace_back([&,i]{loop(i);});}catch(...){shutdown();throw;}}
 void shutdown(){{std::lock_guard lock(m_);stop_=true;}start_.notify_all();for(auto&t:threads_)if(t.joinable())t.join();}
 ~Parallel(){shutdown();}
 Result run(std::shared_ptr<const Snapshot> pin,std::span<const float>q,size_t k,size_t workers=4,std::optional<int>a={},std::function<void(Id)>visit={}){
 const Snapshot&s=*pin;
 if(workers<1||workers>4||q.size()!=s.dimension)throw std::invalid_argument("configuration");for(auto x:q)if(!std::isfinite(x))throw std::invalid_argument("nonfinite");if(!k)return {s.version,0,{}};
 std::lock_guard query_lock(query_mutex_);
 if(cached_!=pin||cached_workers_!=workers){cached_=std::move(pin);cached_workers_=workers;auto it=s.catalog.rows().begin();size_t offset=0;for(size_t w=0;w<=workers;++w){auto next=s.catalog.rows().size()*w/workers;std::advance(it,next-offset);offset=next;bounds_[w]=it;}}
 {std::lock_guard lock(m_);snapshot_=&s;q_=q;k_=k;workers_=workers;attr_=a;visit_=std::move(visit);finished_=0;++generation_;}start_.notify_all();
 {std::unique_lock lock(m_);done_.wait(lock,[&]{return finished_==4;});}
 for(auto&e:errors_)if(e)std::rethrow_exception(e);TopK top(k);size_t n=0;for(size_t w=0;w<4;++w){top.merge(hits_[w]);n+=counts_[w];}return {s.version,n,top.drain()};
 }
};
}
