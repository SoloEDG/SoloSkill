#include "/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-009/native/queue.hpp"
#include <algorithm>
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <cstdint>
#include <iostream>
#include <latch>
#include <mutex>
#include <thread>
#include <vector>
#include <sys/resource.h>

using Clock=std::chrono::steady_clock;
double cpuSeconds(const rusage&u){return u.ru_utime.tv_sec+u.ru_utime.tv_usec*1e-6+u.ru_stime.tv_sec+u.ru_stime.tv_usec*1e-6;}
int main(int argc,char**argv){
 if(argc!=6){std::cerr<<"usage: bench-f2 busy|cv|hybrid COUNT GAP_US WORKERS BURST\n";return 2;}
 const std::string mode=argv[1];const int n=std::stoi(argv[2]),gap=std::stoi(argv[3]),workers=std::stoi(argv[4]),burst=std::stoi(argv[5]);
 if((mode!="busy"&&mode!="cv"&&mode!="hybrid")||n<=0||gap<=0||workers<=0||burst<=0||n%burst)return 2;
 WorkDeque baseline(n);std::mutex waitMutex;std::condition_variable cv;std::atomic<int> available{0};
 std::vector<Clock::time_point> submitted(n);std::vector<uint64_t> latency(n,0);
 std::vector<std::atomic<unsigned char>> seen(n);std::atomic<int> completed{0};std::atomic<bool> finished{false};
 std::latch ready(workers),go(1);std::vector<std::thread> threads;
 auto record=[&](uint64_t id){
   auto now=Clock::now();latency[id]=std::chrono::duration_cast<std::chrono::nanoseconds>(now-submitted[id]).count();
   seen[id].fetch_add(1,std::memory_order_relaxed);completed.fetch_add(1,std::memory_order_release);
 };
 for(int w=0;w<workers;++w)threads.emplace_back([&]{
   ready.count_down();go.wait();
   for(;;){
     uint64_t id=0;bool got=false;
     if(mode=="busy"){
       got=baseline.steal(id);
       if(!got){if(finished.load(std::memory_order_acquire)&&completed.load(std::memory_order_acquire)==n)break;std::this_thread::yield();}
     } else {
       if(mode=="hybrid"){
         const auto until=Clock::now()+std::chrono::microseconds(50);
         while(Clock::now()<until){
           if(baseline.steal(id)){got=true;break;}
           if(finished.load(std::memory_order_acquire))break;
           std::this_thread::yield();
         }
       }
       if(!got){
         std::unique_lock lock(waitMutex);
         cv.wait(lock,[&]{return available.load(std::memory_order_acquire)>0||finished.load(std::memory_order_acquire);});
         got=baseline.steal(id);
         if(!got&&finished.load(std::memory_order_acquire)&&available.load(std::memory_order_acquire)==0)break;
       }
     }
     if(got){available.fetch_sub(1,std::memory_order_release);record(id);}
   }
 });
 ready.wait();rusage before{},after{};getrusage(RUSAGE_SELF,&before);
 auto start=Clock::now();go.count_down();
 for(int i=0;i<n;++i){
   std::this_thread::sleep_until(start+std::chrono::microseconds((long long)(i/burst+1)*gap));
   submitted[i]=Clock::now();
   {
     std::lock_guard lock(waitMutex);
     available.fetch_add(1,std::memory_order_release);
     if(!baseline.push(i)){std::cerr<<"unexpected full\n";return 1;}
   }
   if(mode!="busy")cv.notify_one();
 }
 finished.store(true,std::memory_order_release);cv.notify_all();
 for(auto&t:threads)t.join();
 getrusage(RUSAGE_SELF,&after);auto wall=std::chrono::duration<double>(Clock::now()-start).count();
 int missing=0,duplicates=0;for(int i=0;i<n;++i){auto count=seen[i].load();if(!count)++missing;if(count>1)duplicates+=count-1;}
 std::sort(latency.begin(),latency.end());
 auto p50=latency[n/2]/1000.0,p99=latency[std::min(n-1,n*99/100)]/1000.0,max=latency.back()/1000.0;
 bool exact=!missing&&!duplicates&&completed==n;
 std::cout<<"{\"mode\":\""<<mode<<"\",\"tasks\":"<<n<<",\"gapUs\":"<<gap
   <<",\"workers\":"<<workers<<",\"burst\":"<<burst<<",\"wallSeconds\":"<<wall<<",\"cpuSeconds\":"<<(cpuSeconds(after)-cpuSeconds(before))
   <<",\"p50LatencyUs\":"<<p50<<",\"p99LatencyUs\":"<<p99<<",\"maxLatencyUs\":"<<max
   <<",\"peakRssBytes\":"<<after.ru_maxrss<<",\"missing\":"<<missing<<",\"duplicates\":"<<duplicates
   <<",\"exactOnce\":"<<(exact?"true":"false")<<"}\n";
 return exact?0:1;
}
