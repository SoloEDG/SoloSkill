#include "/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-009/native/scheduler.hpp"
#include <atomic>
#include <iostream>
#include <thread>

int main(int argc,char**argv){
 std::string mode=argc>1?argv[1]:"before-start";
 if(mode=="before-start"){
  TaskScheduler s({{{},100},{{0},100}},2,2);
  std::cout<<"submit0="<<int(s.submit(0))<<" submit1="<<int(s.submit(1))<<'\n';
  s.close();s.join();auto r=s.results();
  std::cout<<"after close/join before start: "<<stateName(r[0].state)<<' '<<stateName(r[1].state)<<'\n';
  s.start();s.join();r=s.results();
  std::cout<<"after later start/join: "<<stateName(r[0].state)<<' '<<stateName(r[1].state)<<'\n';
  return 0;
 }
 if(mode=="start-close-race"){
  int nonterminal=0;
  for(int repeat=0;repeat<200;++repeat){
   TaskScheduler s({{{},100000}},4,1);s.submit(0);
   std::atomic<bool> go{false};
   std::thread starter([&]{while(!go.load(std::memory_order_acquire)){}s.start();});
   std::thread closer([&]{while(!go.load(std::memory_order_acquire)){}s.close();s.join();});
   go.store(true,std::memory_order_release);starter.join();closer.join();
   auto state=s.results()[0].state;
   if(state!=TaskState::completed&&state!=TaskState::cancelled&&state!=TaskState::rejected)++nonterminal;
   s.join();
  }
  std::cout<<"start-close race 200 repeats: nonterminal after closer join="<<nonterminal<<'\n';return 0;
 }
 if(mode=="double-join"){
  TaskScheduler s({{{},5000000}},2,1);s.submit(0);s.start();
  std::atomic<bool> go{false};
  std::thread a([&]{while(!go.load(std::memory_order_acquire)){}s.join();});
  std::thread b([&]{while(!go.load(std::memory_order_acquire)){}s.join();});
  go.store(true,std::memory_order_release);a.join();b.join();
  std::cout<<"double join state="<<stateName(s.results()[0].state)<<'\n';return 0;
 }
 return 2;
}
