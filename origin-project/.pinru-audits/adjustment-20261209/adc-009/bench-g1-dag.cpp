#include <algorithm>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <deque>
#include <iostream>
#include <mutex>
#include <thread>
#include <vector>
#include <sys/resource.h>

using Clock=std::chrono::steady_clock;
uint64_t payload(uint64_t x,unsigned work){for(unsigned i=0;i<work;++i)x=(x^(x>>13))*0x9e3779b97f4a7c15ULL+17;return x;}
int main(int argc,char**argv){
 if(argc!=6){std::cerr<<"usage: bench-g1-dag mutex|mutex-batch chain|tree|layered TASKS WORKERS WORK\n";return 2;}
 std::string mode=argv[1],shape=argv[2];int n=std::stoi(argv[3]),workers=std::stoi(argv[4]);unsigned work=std::stoul(argv[5]);
 if((mode!="mutex"&&mode!="mutex-batch")||(shape!="chain"&&shape!="tree"&&shape!="layered")||n<=0||workers<=0||work>1000)return 2;
 constexpr int width=256;
 if(shape=="layered"&&n%width)return 2;
 std::vector<std::vector<int>> parents(n),successors(n);
 for(int i=1;i<n;++i){
   if(shape=="chain")parents[i].push_back(i-1);
   else if(shape=="tree")parents[i].push_back((i-1)/2);
   else if(i>=width){parents[i].push_back(i-width);parents[i].push_back((i/width-1)*width+(i+1)%width);}
   for(auto p:parents[i])successors[p].push_back(i);
 }
 std::vector<uint64_t> reference(n),result(n);
 for(int i=0;i<n;++i){uint64_t input=i;for(auto p:parents[i])input^=reference[p];reference[i]=payload(input,work);}
 std::vector<int> remaining(n);std::deque<int> ready;
 for(int i=0;i<n;++i){remaining[i]=parents[i].size();if(!remaining[i])ready.push_back(i);}
 std::atomic<int> completed{0};std::mutex mutex;std::vector<std::thread> threads;
 auto start=Clock::now();
 for(int w=0;w<workers;++w)threads.emplace_back([&]{
   std::vector<int> chunk;chunk.reserve(16);
   for(;;){
     chunk.clear();
     {std::lock_guard lock(mutex);
       const int batch=mode=="mutex-batch"?16:1;
       for(int i=0;i<batch&&!ready.empty();++i){chunk.push_back(ready.front());ready.pop_front();}}
     if(chunk.empty()){if(completed.load(std::memory_order_acquire)==n)break;std::this_thread::yield();continue;}
     for(auto id:chunk){
       uint64_t input=id;for(auto p:parents[id])input^=result[p];result[id]=payload(input,work);
       {std::lock_guard lock(mutex);
         for(auto child:successors[id])if(--remaining[child]==0)ready.push_back(child);
         completed.fetch_add(1,std::memory_order_release);
       }
     }
   }
 });
 for(auto&t:threads)t.join();auto seconds=std::chrono::duration<double>(Clock::now()-start).count();
 int mismatches=0;for(int i=0;i<n;++i)if(result[i]!=reference[i])++mismatches;
 struct rusage usage{};getrusage(RUSAGE_SELF,&usage);
 std::cout<<"{\"mode\":\""<<mode<<"\",\"shape\":\""<<shape<<"\",\"tasks\":"<<n
  <<",\"workers\":"<<workers<<",\"work\":"<<work<<",\"seconds\":"<<seconds
  <<",\"tasksPerSecond\":"<<(n/seconds)<<",\"peakRssBytes\":"<<usage.ru_maxrss
  <<",\"mismatches\":"<<mismatches<<"}\n";
 return mismatches?1:0;
}
