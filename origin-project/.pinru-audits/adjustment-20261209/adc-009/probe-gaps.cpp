#include "/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-009/native/queue.hpp"
#include <atomic>
#include <iostream>
#include <latch>
#include <thread>
#include <vector>

int main() {
  // G1: a child with id 1 depends on parent id 0. A FIFO thief observes
  // submission order, not dependency readiness.
  WorkDeque dependencyQueue(2);
  dependencyQueue.push(1);
  dependencyQueue.push(0);
  uint64_t first = 999;
  bool got = dependencyQueue.steal(first);
  std::cout << "G1 child_depends_on_parent: first_steal=" << first
            << " got=" << got << " ready=" << (first == 0) << '\n';

  // G9: the current queue explicitly promises one owner. Exercise the
  // requested two-producer workflow under TSan and check admitted IDs.
  constexpr int n = 10000;
  WorkDeque producerQueue(n);
  std::latch go(1);
  std::atomic<int> accepted{0};
  std::thread a([&] { go.wait(); for (int i=0;i<n/2;++i) if(producerQueue.push(i)) ++accepted; });
  std::thread b([&] { go.wait(); for (int i=n/2;i<n;++i) if(producerQueue.push(i)) ++accepted; });
  go.count_down();
  a.join(); b.join();
  std::vector<unsigned char> seen(n, 0);
  int drained=0, duplicates=0, invalid=0;
  uint64_t x=0;
  while(producerQueue.steal(x)) {
    ++drained;
    if(x>=n) ++invalid;
    else if(seen[x]++) ++duplicates;
  }
  std::cout << "G9 two_producers: accepted=" << accepted
            << " drained=" << drained << " duplicates=" << duplicates
            << " invalid=" << invalid << " missing=";
  int missing=0; for(auto v:seen) if(!v) ++missing;
  std::cout << missing << '\n';
}
