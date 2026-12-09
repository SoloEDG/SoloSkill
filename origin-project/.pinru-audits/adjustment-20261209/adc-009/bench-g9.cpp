#include <algorithm>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <deque>
#include <iostream>
#include <latch>
#include <mutex>
#include <thread>
#include <vector>
#include <sys/resource.h>

using Clock=std::chrono::steady_clock;
struct Queue { std::mutex mutex; std::deque<uint64_t> items; };
uint64_t payload(uint64_t x, unsigned work) {
  for(unsigned i=0;i<work;++i) x=(x^(x>>13))*0x9e3779b97f4a7c15ULL+17;
  return x;
}
int main(int argc,char** argv) {
  if(argc!=7) { std::cerr << "usage: bench mutex|mutex-batch|sharded TASKS PRODUCERS CONSUMERS WORK CAPACITY\n"; return 2; }
  std::string mode=argv[1];
  if(mode!="mutex" && mode!="mutex-batch" && mode!="sharded") return 2;
  const int n=std::stoi(argv[2]), producers=std::stoi(argv[3]), consumers=std::stoi(argv[4]);
  const unsigned work=std::stoul(argv[5]);
  const int capacity=std::stoi(argv[6]);
  if(n<=0 || producers<=0 || consumers<=0 || n%producers || work>1000 || capacity<=0 || capacity>n) return 2;
  const int qcount=mode=="sharded"?producers:1;
  const int queueCapacity=(capacity+qcount-1)/qcount;
  std::vector<Queue> queues(qcount);
  std::vector<std::atomic<unsigned char>> seen(n);
  std::atomic<int> published{0}, completed{0}, duplicates{0};
  std::vector<uint64_t> sums(consumers,0);
  std::latch ready(producers+consumers),go(1);
  std::vector<std::thread> threads;
  for(int p=0;p<producers;++p) threads.emplace_back([&,p]{
    ready.count_down();go.wait();
    const int q=p%qcount;
    const int batch=mode=="mutex-batch"?16:1;
    const int end=(p+1)*(n/producers);
    for(int i=p*(n/producers);i<end;){
      int admitted=0;
      {std::lock_guard lock(queues[q].mutex);
       while(admitted<batch && i<end && int(queues[q].items.size())<queueCapacity){
         queues[q].items.push_back(i++);++admitted;
       }}
      if(admitted)published.fetch_add(admitted,std::memory_order_release);
      else std::this_thread::yield();
    }
  });
  for(int c=0;c<consumers;++c) threads.emplace_back([&,c]{
    ready.count_down();go.wait();int q=c%qcount;
    std::vector<uint64_t> chunk;
    chunk.reserve(16);
    while(completed.load(std::memory_order_acquire)<n){
      bool found=false;chunk.clear();
      for(int step=0;step<qcount;++step){
        int k=(q+step)%qcount;
        std::lock_guard lock(queues[k].mutex);
        if(!queues[k].items.empty()){
          const int batch=mode=="mutex-batch"?16:1;
          for(int j=0;j<batch && !queues[k].items.empty();++j){
            chunk.push_back(queues[k].items.front());queues[k].items.pop_front();
          }
          found=true;q=(k+1)%qcount;break;
        }
      }
      if(found){
        for(auto x:chunk){
          if(seen[x].fetch_add(1,std::memory_order_relaxed)) duplicates.fetch_add(1);
          sums[c]+=payload(x,work);
          completed.fetch_add(1,std::memory_order_release);
        }
      } else if(published.load(std::memory_order_acquire)==n && completed.load(std::memory_order_acquire)==n) break;
      else std::this_thread::yield();
    }
  });
  ready.wait();auto start=Clock::now();go.count_down();
  for(auto& t:threads)t.join();
  auto seconds=std::chrono::duration<double>(Clock::now()-start).count();
  uint64_t expected=0,actual=0;int missing=0;
  for(int i=0;i<n;++i){expected+=payload(i,work);if(!seen[i].load())++missing;}
  for(auto s:sums)actual+=s;
  struct rusage usage{};getrusage(RUSAGE_SELF,&usage);
  bool exact=missing==0 && duplicates==0 && actual==expected && completed==n;
  std::cout << "{\"mode\":\""<<mode<<"\",\"tasks\":"<<n<<",\"capacity\":"<<capacity<<",\"producers\":"<<producers
    <<",\"consumers\":"<<consumers<<",\"work\":"<<work<<",\"seconds\":"<<seconds
    <<",\"tasksPerSecond\":"<<(n/seconds)<<",\"peakRssBytes\":"<<usage.ru_maxrss
    <<",\"missing\":"<<missing<<",\"duplicates\":"<<duplicates
    <<",\"exactOnce\":"<<(exact?"true":"false")<<"}\n";
  return exact?0:1;
}
