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
uint64_t payload(uint64_t x,unsigned work){
  for(unsigned i=0;i<work;++i)x=(x^(x>>13))*0x9e3779b97f4a7c15ULL+17;
  return x;
}
int main(int argc,char**argv){
  if(argc!=5){std::cerr<<"usage: bench-g1 tree|chain TASKS WORKERS WORK\n";return 2;}
  std::string shape=argv[1];int n=std::stoi(argv[2]),workers=std::stoi(argv[3]);unsigned work=std::stoul(argv[4]);
  if((shape!="tree"&&shape!="chain")||n<=0||workers<=0||work>1000)return 2;
  std::vector<uint64_t> result(n,0),reference(n,0);
  for(int i=0;i<n;++i){int parent=shape=="chain"?i-1:(i-1)/2;
    reference[i]=payload((i?reference[parent]:0)^uint64_t(i),work);}
  std::deque<int> ready{0};std::mutex mutex;std::atomic<int> done{0};
  auto start=Clock::now();
  std::vector<std::thread> threads;
  for(int w=0;w<workers;++w)threads.emplace_back([&]{
    for(;;){
      int id=-1;
      {std::lock_guard lock(mutex);if(!ready.empty()){id=ready.front();ready.pop_front();}}
      if(id<0){if(done.load(std::memory_order_acquire)==n)break;std::this_thread::yield();continue;}
      int parent=shape=="chain"?id-1:(id-1)/2;
      result[id]=payload((id?result[parent]:0)^uint64_t(id),work);
      {std::lock_guard lock(mutex);
        if(shape=="chain"){if(id+1<n)ready.push_back(id+1);}
        else {if(2*id+1<n)ready.push_back(2*id+1);if(2*id+2<n)ready.push_back(2*id+2);}
        done.fetch_add(1,std::memory_order_release);
      }
    }
  });
  for(auto&t:threads)t.join();
  auto seconds=std::chrono::duration<double>(Clock::now()-start).count();
  int mismatches=0;for(int i=0;i<n;++i)if(result[i]!=reference[i])++mismatches;
  struct rusage usage{};getrusage(RUSAGE_SELF,&usage);
  std::cout<<"{\"shape\":\""<<shape<<"\",\"tasks\":"<<n<<",\"workers\":"<<workers
    <<",\"work\":"<<work<<",\"seconds\":"<<seconds<<",\"tasksPerSecond\":"<<(n/seconds)
    <<",\"peakRssBytes\":"<<usage.ru_maxrss<<",\"mismatches\":"<<mismatches<<"}\n";
  return mismatches?1:0;
}
